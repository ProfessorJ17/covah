/* LP2 browser swarm worker — runs grind27 (C engine compiled to WASM)
 * inside a Web Worker. Zero install: any modern browser can contribute CPU.
 *
 * Lifecycle: page posts {type:'start', server, token, name} -> loop
 *   GET /lease -> run chunk in fresh WASM instance -> POST /report -> repeat.
 * Page posts {type:'stop'} between chunks (a running chunk finishes first —
 * the lease auto-requeues if the tab dies mid-chunk).
 *
 * Engine files (engine.dat, panel_lm.f32, english_quadgrams.txt) are fetched
 * once from <server>/dl/ and kept as ArrayBuffers; each chunk instantiates a
 * fresh Module so engine state can never leak between chunks.
 */
"use strict";

let CFG = null;          // {server, token, name, engineDat, panel, qgrams}
let STOP = false;
let createMod = null;    // emscripten module factory (set by init)
let wasmBinary = null;   // grind27.wasm bytes (passed to every Module)
let engLog = [];         // ring buffer of engine stdout/stderr for diagnostics
const TABLES = {};       // seed_table name -> Uint8Array (fetched once per session)
function engCap(s) { engLog.push(String(s)); if (engLog.length > 300) engLog.shift(); }
function engTail(n) { return engLog.slice(-n).join(" | ").slice(0, 900); }

function log(m) { postMessage({ type: "log", msg: m }); }
function status(m) { postMessage({ type: "status", msg: m }); }
function fmt(n) {
  if (n == null) return "–";
  if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
  if (n >= 1e3) return (n / 1e3).toFixed(1) + "k";
  return "" + Math.round(n);
}
function deviceStr() {
  const ua = (typeof navigator !== "undefined" && navigator.userAgent) || "";
  let os = "device", br = "browser";
  if (/Android/i.test(ua)) os = "Android";
  else if (/iPhone|iPad|iPod/i.test(ua)) os = "iOS";
  else if (/Windows/i.test(ua)) os = "Windows";
  else if (/Mac OS X|Macintosh/i.test(ua)) os = "macOS";
  else if (/Linux/i.test(ua)) os = "Linux";
  if (/Edg\//.test(ua)) br = "Edge";
  else if (/OPR\/|Opera/i.test(ua)) br = "Opera";
  else if (/Firefox\//.test(ua)) br = "Firefox";
  else if (/Chrome\//.test(ua)) br = "Chrome";
  else if (/Safari\//.test(ua)) br = "Safari";
  const model = (ua.match(/\(([^)]*)\)/) || [])[1] || "";
  return os + " · " + br + (model ? " · " + model.split(";")[0].trim() : "");
}

async function fetchBuf(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + " -> HTTP " + r.status);
  return r.arrayBuffer();
}

// /dl/ sends no cache headers — heuristic caching can hand a stale
// grind27.js to a fresh grind27.wasm (or vice versa) and the pair fails
// to instantiate. Bust every engine-file fetch once per session.
const DL_V = Date.now();
function dlUrl(name) {
  return CFG.server.replace(/\/$/, "") + "/dl/" + name + "?v=" + DL_V;
}

async function api(path, data) {
  const opt = data === undefined
    ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
  const r = await fetch(CFG.server.replace(/\/$/, "") + path, opt);
  if (r.status === 204) return null;
  const body = await r.text();
  try { return JSON.parse(body); } catch (e) { return {}; }
}

/* ---- IndexedDB checkpoint: resume a part where the last slice stopped ---- */
const IDB_NAME = "lp2swarm", IDB_STORE = "ckpt";
function idbOpen() {
  return new Promise((res, rej) => {
    const r = indexedDB.open(IDB_NAME, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(IDB_STORE);
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}
async function idbGet(k) {
  try {
    const db = await idbOpen();
    return await new Promise((res) => {
      const t = db.transaction(IDB_STORE).objectStore(IDB_STORE).get(k);
      t.onsuccess = () => res(t.result); t.onerror = () => res(null);
    });
  } catch (e) { return null; }
}
async function idbPut(k, v) {
  try {
    const db = await idbOpen();
    await new Promise((res) => {
      const t = db.transaction(IDB_STORE, "readwrite").objectStore(IDB_STORE).put(v, k);
      t.onsuccess = res; t.onerror = res;
    });
  } catch (e) { /* storage full/blocked — resume just won't persist */ }
}
async function idbDel(k) {
  try {
    const db = await idbOpen();
    await new Promise((res) => {
      const t = db.transaction(IDB_STORE, "readwrite").objectStore(IDB_STORE).delete(k);
      t.onsuccess = res; t.onerror = res;
    });
  } catch (e) {}
}

/* ---- harvest engine outputs (mirrors worker.py) ---- */
// `read` returns file text or null — works on MEMFS or a carried snapshot
function harvest(read, rd) {
  const out = { best_pmax: 0, best_word: null, n_candidates: 0, flagged: [], candidates: [], seeds_done: 0 };
  const readIf = (p) => read(p);
  const stName = readIf(rd + "/STATUS.json.tmp") !== null ? rd + "/STATUS.json.tmp" : rd + "/STATUS.json";
  const stTxt = readIf(stName);
  if (stTxt) {
    // engine emits Windows paths unescaped — same lenient parse as worker.py
    let stj;
    try { stj = JSON.parse(stTxt); }
    catch (e) { stj = JSON.parse(stTxt.replace(/\\(?!["\\/bfnrtu])/g, "\\\\")); }
    for (const w of stj.workers || []) {
      out.seeds_done += w.seeds_done || 0;
      if ((w.best_pmax || 0) > out.best_pmax) { out.best_pmax = w.best_pmax; out.best_word = w.best_word; }
      if (w.flagged_survivors) out.flagged.push(...w.flagged_survivors);
    }
  }
  const candTxt = readIf(rd + "/candidates.jsonl");
  if (candTxt) {
    for (const line of candTxt.split("\n")) {
      if (!line.trim()) continue;
      let row; try { row = JSON.parse(line); } catch (e) { continue; }
      out.n_candidates++;
      out.candidates.push(row);
      if ((row.pmax || 0) > out.best_pmax) { out.best_pmax = row.pmax; out.best_word = row.seed; }
    }
  }
  const hc = readIf(rd + "/HIT-CANDIDATE.json");
  if (hc) { try { out.flagged.push(JSON.parse(hc)); } catch (e) {} }
  return out;
}

const SLICE_S = 150;         // engine seconds per callMain slice — short enough
                             // that the IndexedDB checkpoint saves progress
                             // every ~2.5 min, so phone sleeps lose little work
const MAX_SLICES = 90;       // ~30 h hard cap per chunk

function parseJsonLenient(t) {
  try { return JSON.parse(t); }
  catch (e) { return JSON.parse(t.replace(/\\(?!["\\/bfnrtu])/g, "\\\\")); }
}

// snapshot every file in rd/ so the next fresh Module can resume from it
function snapshotRD(FS, rd) {
  const files = {};
  let names = [];
  try { names = FS.readdir(rd); } catch (e) { return files; }
  for (const n of names) {
    try {
      const st = FS.stat(rd + "/" + n);
      if (FS.isDir(st.mode)) continue;
      files[n] = FS.readFile(rd + "/" + n);   // Uint8Array
    } catch (e) {}
  }
  return files;
}

function statusFromSnap(rdFiles) {
  const t = rdFiles["STATUS.json"] || rdFiles["STATUS.json.tmp"];
  if (!t) return null;
  try { return parseJsonLenient(new TextDecoder().decode(t)); } catch (e) { return null; }
}

async function spawnModule(rdName, rdFiles, writePlan, tableName) {
  // this emscripten build has no wasmBinary config — feed it the bytes via
  // the instantiateWasm hook instead (avoids any locateFile/MIME issues)
  const mod = await createMod({ noInitialRun: true,
    instantiateWasm: (info, recv) => {
      WebAssembly.instantiate(wasmBinary, info)
        .then(r => recv(r.instance))
        .catch(e => postMessage({ type: "error", msg: "wasm instantiate: " + e }));
    },
    print: (...a) => engCap(a.join(" ")),
    printErr: (...a) => engCap("ERR " + a.join(" ")) });
  const FS = mod.FS;
  FS.writeFile("/engine.dat", CFG.engineDat);
  FS.writeFile("/panel_lm.f32", CFG.panel);
  FS.writeFile("/english_quadgrams.txt", CFG.qgrams);
  if (tableName && TABLES[tableName]) FS.writeFile("/" + tableName, TABLES[tableName]);
  FS.mkdir(rdName);
  if (writePlan) FS.writeFile("/plan.json", writePlan);
  for (const n of Object.keys(rdFiles)) FS.writeFile(rdName + "/" + n, rdFiles[n]);
  return mod;
}

async function runChunk(lease) {
  const t0 = Date.now();
  status("running " + lease.id + " (" + lease.lane + ") — wasm, sliced");
  const rdName = "/rd_" + lease.id.replace(/[^A-Za-z0-9_-]/g, "_");
  // seed_table lanes (e.g. wordlist string-seeds): fetch the key table once
  // per session; engine resolves the filename relative to MEMFS root
  let tableName = null;
  if (lease.seed_table) {
    tableName = lease.seed_table;
    if (!TABLES[tableName]) {
      try {
        TABLES[tableName] = new Uint8Array(await fetchBuf(dlUrl(tableName)));
        log("fetched seed table " + tableName + " (" + fmt(TABLES[tableName].length) + ")");
      } catch (e) {
        status(lease.id + " — seed table fetch failed: " + e);
        await api("/report", { chunk_id: lease.id, token: CFG.token,
          failed: true, error: "seed_table fetch: " + e });
        return;
      }
    }
  }
  const planJson = JSON.stringify({
    lane: lease.id, reducer: lease.reducer, relation: lease.relation,
    offset: lease.offset || 0, from: lease.seed_start, to: lease.seed_end,
    cand_bar: lease.cand_bar, claim_bar: lease.claim_bar,
    ...(tableName ? { seed_table: tableName } : {}),
    ...(lease.gen ? { gen: lease.gen } : {}),
  });

  // The C runtime can't re-enter main (NVEC mismatch), so each slice gets a
  // FRESH Module; the run-dir is snapshotted out and restored so the engine
  // resumes from STATUS.json exactly like a restarted native worker.
  // checkpoint key = chunk + part — survives tab close / browser restart so a
  // suspended phone resumes mid-part instead of restarting from zero
  const ckKey = lease.id + "#" + (lease.part != null ? lease.part : "w");
  let rdFiles = {}, done = false, slices = 0, lastSeeds = -1, stall = 0, rep = null;
  let lastSliceErr = null;
  const saved = await idbGet(ckKey);
  if (saved && saved.rdFiles) {
    rdFiles = saved.rdFiles;
    status(lease.id + " resuming checkpoint — " + fmt(saved.seeds || 0) + " seeds already done");
  }
  while (!done && !STOP && slices < MAX_SLICES) {
    let mod = await spawnModule(rdName, rdFiles, planJson, tableName);
    try {
      mod.callMain(["--data", "engine.dat", "--plan", "/plan.json",
                    "--run-dir", rdName, "--threads", "1",
                    "--seconds", String(SLICE_S)]);
      rdFiles = snapshotRD(mod.FS, rdName);
      const st = statusFromSnap(rdFiles);
      const agg = (st && st.aggregate) || {};
      idbPut(ckKey, { rdFiles, seeds: agg.seeds_done || 0, t: Date.now() });
      done = ((st && st.lanes_completed) || []).includes(lease.id) ||
             (agg.lane_coverage_fraction || 0) >= 0.9999999;
      const sd = agg.seeds_done || 0;
      status(lease.id + " slice " + (slices + 1) + " — " +
             ((agg.lane_coverage_fraction || 0) * 100).toFixed(1) + "% · " +
             fmt(sd) + " seeds");
      if (sd === lastSeeds) stall++; else { stall = 0; lastSeeds = sd; }
      if (done) {
        const read = (p) => {
          const b = rdFiles[p.slice(rdName.length + 1)];
          return b ? new TextDecoder().decode(b) : null;
        };
        const h = harvest(read, rdName);
        rep = {
          chunk_id: lease.id, part: lease.part, token: CFG.token, worker: CFG.name,
          specs: { os: "browser-wasm",
                   cpu: (typeof navigator !== "undefined" && navigator.hardwareConcurrency) || 1,
                   ram: (typeof navigator !== "undefined" && navigator.deviceMemory)
                        ? navigator.deviceMemory + "GB" : "wasm",
                   python: "js", device: deviceStr() },
          best_pmax: h.best_pmax, best_word: h.best_word,
          n_candidates: h.n_candidates, flagged: h.flagged,
          candidates: h.candidates.slice(0, 2000),
          elapsed_s: Math.round((Date.now() - t0) / 100) / 10,
          seeds_done: h.seeds_done,
        };
      }
    } catch (e) {
      lastSliceErr = String(e && e.message || e).slice(0, 300);
      log("slice " + (slices + 1) + " exception: " + lastSliceErr);
    } finally {
      mod = null;   // drop instance — wasm memory reclaimed by GC
    }
    slices++;
    if (!done && !STOP && stall < 3) {
      try { await api("/renew", { token: CFG.token, chunk_id: lease.id, minutes: 45 }); }
      catch (e) { log("renew failed: " + e + " — continuing anyway"); }
    }
  }
  if (!rep) {
    rep = { chunk_id: lease.id, part: lease.part, token: CFG.token, worker: CFG.name,
            failed: true, error: ("wasm incomplete: done=" + done +
            " slices=" + slices + " stall=" + stall +
            (lastSliceErr ? " | exc: " + lastSliceErr : "") +
            " | engine: " + engTail(6)).slice(0, 950) };
  } else if (!done || rep.seeds_done <= 0) {
    rep.failed = true;
    rep.error = ("wasm incomplete: done=" + done + " slices=" + slices +
                " seeds_done=" + rep.seeds_done +
                " | engine: " + engTail(6)).slice(0, 950);
  }
  // success => part credited, checkpoint obsolete; failure => keep it so the
  // next lease of this part resumes where the engine left off
  if (rep && !rep.failed && rep.seeds_done > 0) idbDel(ckKey);
  return rep;
}

async function loop() {
  let chunks = 0, reclaiming = false;
  while (!STOP) {
    let lease;
    try { lease = await api("/lease?token=" + encodeURIComponent(CFG.token) + "&minutes=90&small=1&engine=wasm&name=" + encodeURIComponent(CFG.name || "")); }
    catch (e) { log("lease error: " + e); await new Promise(r => setTimeout(r, 30000)); continue; }
    if (!lease || !lease.id) {
      // stale/unknown token (e.g. coordinator state rebuilt) — re-claim the
      // same name+email once and keep going instead of stalling forever
      const lerr = String((lease && lease.error) || "");
      if (!reclaiming && CFG.name && /register|token|401/i.test(lerr)) {
        reclaiming = true;
        status("identity token rejected — reclaiming " + CFG.name + "…");
        try {
          const r = await api("/register", { name: CFG.name, email: CFG.email || null });
          if (r && r.token) {
            CFG.token = r.token;
            postMessage({ type: "token", token: r.token });
            status("identity reclaimed — resuming");
          } else {
            status("reclaim failed: " + ((r && r.error) || "unknown") +
                   " — resubmit your tag on the dashboard");
          }
        } catch (e) { status("reclaim error: " + e); }
        reclaiming = false;
        await new Promise(r => setTimeout(r, 5000));
        continue;
      }
      status("no work — retrying in 60s"); await new Promise(r => setTimeout(r, 60000)); continue;
    }
    let rep;
    try { rep = await runChunk(lease); }
    catch (e) {
      rep = { chunk_id: lease.id, part: lease.part, token: CFG.token, worker: CFG.name,
              failed: true, error: ("wasm exception: " + (e && e.message || e)).slice(0, 300) };
    }
    try { await api("/report", rep); } catch (e) { log("report failed: " + e + " — lease will requeue"); }
    chunks++;
    postMessage({ type: "chunk", chunk: lease.id, lane: lease.lane,
                  best_pmax: rep.best_pmax, seeds_done: rep.seeds_done,
                  failed: !!rep.failed, total: chunks });
  }
  status("stopped");
  postMessage({ type: "stopped" });
}

self.onmessage = async (ev) => {
  const m = ev.data || {};
  if (m.type === "start" && !CFG) {
    CFG = m;
    try {
      status("loading engine (~2 MB)…");
      const [engineDat, panel, qgrams] = await Promise.all([
        fetchBuf(dlUrl("engine.dat")),
        fetchBuf(dlUrl("panel_lm.f32")),
        fetchBuf(dlUrl("english_quadgrams.txt")),
      ]);
      CFG.engineDat = new Uint8Array(engineDat);
      CFG.panel = new Uint8Array(panel);
      CFG.qgrams = new Uint8Array(qgrams);
      log("fetching grind27.js / grind27.wasm…");
      wasmBinary = await fetchBuf(dlUrl("grind27.wasm"));
      const jsBuf = await fetchBuf(dlUrl("grind27.js"));
      // load the emscripten glue via a blob URL — importScripts is CORS-clean
      // and doesn't depend on the /dl/ response MIME type.
      const blob = new Blob([jsBuf], { type: "text/javascript" });
      importScripts(URL.createObjectURL(blob));
      createMod = self.createGrind27;
      if (!createMod) throw new Error("emscripten factory not found (createGrind27)");
      status("engine ready — grinding");
      loop();
    } catch (e) {
      status("init failed: " + (e && e.message || e));
      postMessage({ type: "error", msg: String(e && e.message || e) });
    }
  } else if (m.type === "stop") {
    STOP = true;
  }
};
