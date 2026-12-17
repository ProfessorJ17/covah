// CIPHER-LOCK VIIxXI — grid gate + 3-way XOR share merger + vault reveal.
// No secrets live in this file. The answer only ever exists as the XOR of
// three shares that solvers must recover from the feed, the spectrogram,
// and the prime-indexed cells of the matrix.

const STAGE1_ANSWER = 197; // R3C9 — unique cell satisfying the three directives.
const MAX_WRONG_PICKS = 3;

const grid = document.getElementById('node-grid');
const consoleEl = document.getElementById('console');
const consoleTitle = document.getElementById('console-title');
const consoleDetail = document.getElementById('console-detail');
const vaultScene = document.getElementById('vault-scene');
const chest = document.getElementById('treasure-chest');
const treasureCode = document.getElementById('treasure-code');
const chestHint = document.getElementById('chest-hint');
const submitStrip = document.getElementById('submit-strip');
const shareInputs = ['share-a', 'share-b', 'share-c'].map(id => document.getElementById(id));
const mergeBtn = document.getElementById('merge-btn');
const clearBtn = document.getElementById('clear-btn');
const shareResult = document.getElementById('share-result');

let wrongPicks = 0;
let stage1Solved = false;
let recoveredSecret = null;

/* ---------- stage 1: the 7x11 matrix ---------- */

function setConsole(state, title, detail) {
  consoleEl.dataset.state = state;
  // Scramble effect for console messages
  const glyphs = '!<>-_\\/[]{}—=+*^?#01ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let frame = 0;
  const perChar = 2;
  const interval = setInterval(() => {
    const locked = Math.floor(frame / perChar);
    consoleTitle.textContent = title.split('').map((ch, i) => {
      if (i < locked || ch === ' ') return title[i];
      return glyphs[Math.floor(Math.random() * glyphs.length)];
    }).join('');
    frame++;
    if (locked >= title.length) {
      clearInterval(interval);
      consoleTitle.textContent = title;
      consoleDetail.textContent = detail;
    }
  }, 30);
}

function wireGrid() {
  const cells = grid.querySelectorAll('td');
  cells.forEach(td => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'cell-choice';
    btn.textContent = td.textContent.trim();
    td.textContent = '';
    td.appendChild(btn);

    btn.addEventListener('click', () => {
      if (stage1Solved || btn.disabled) return;
      const value = parseInt(btn.textContent, 10);
      if (value === STAGE1_ANSWER) {
        stage1Solved = true;
        btn.classList.add('correct-pick');
        grid.querySelectorAll('.cell-choice').forEach(b => { b.disabled = true; });
        setConsole('success', 'node accepted // vault unsealed', 'the chamber breathes open. merge the three shares below.');
        // the groove dies — the dead channel takes the airwaves
        bgm.src = 'share_b.wav';
        bgm.load();
        bgm.play().catch(() => {});
        document.body.classList.add('vault-open');
        vaultScene.classList.remove('is-hidden');
        requestAnimationFrame(() => requestAnimationFrame(() => vaultScene.classList.add('is-opening')));
      } else {
        wrongPicks += 1;
        btn.classList.add('wrong-pick');
        btn.disabled = true;
        setConsole('error', 'decoy rejected', `${wrongPicks}/${MAX_WRONG_PICKS} bad nodes opened — the archive is listening.`);
        setTimeout(() => setConsole('idle', 'choose a node', 'select one of the seventy-seven values to test the archive.'), 1400);
        if (wrongPicks >= MAX_WRONG_PICKS) {
          grid.querySelectorAll('.cell-choice').forEach(b => { b.disabled = true; });
          setConsole('error', 'archive sealed', 'Three decoys. The vault resets — the page reloads.');
          setTimeout(() => location.reload(), 1800);
        }
      }
    });
  });
}

/* ---------- stage 2: 3-way XOR share merge ---------- */

function parseHex(str) {
  const clean = str.replace(/[^0-9a-fA-F]/g, '');
  if (!clean.length || clean.length % 2 !== 0) return null;
  const out = new Uint8Array(clean.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(clean.substr(i * 2, 2), 16);
  return out;
}

function xor3(a, b, c) {
  const n = Math.min(a.length, b.length, c.length);
  const out = new Uint8Array(n);
  for (let i = 0; i < n; i++) out[i] = a[i] ^ b[i] ^ c[i];
  return out;
}

function isPrintable(bytes) {
  if (!bytes.length) return false;
  for (const b of bytes) {
    if (b === 0x09 || b === 0x0a || b === 0x0d) continue;
    if (b < 0x20 || b > 0x7e) {
      // allow UTF-8 continuation/lead bytes so unicode secrets still decode
      if (b < 0x80) return false;
    }
  }
  try { return new TextDecoder('utf-8', { fatal: true }).decode(bytes).length > 0; }
  catch { return false; }
}

function mergeShares() {
  shareResult.className = 'share-result';
  shareResult.textContent = '';
  const parts = shareInputs.map(i => parseHex(i.value));
  if (parts.some(p => p === null)) {
    shareResult.classList.add('bad');
    shareResult.textContent = 'all three shares required — hex only, even length.';
    return;
  }
  if (!(parts[0].length === parts[1].length && parts[1].length === parts[2].length)) {
    shareResult.classList.add('bad');
    shareResult.textContent = 'share lengths do not match — one fragment is corrupted.';
    return;
  }
  const merged = xor3(parts[0], parts[1], parts[2]);
  if (!isPrintable(merged)) {
    shareResult.classList.add('bad');
    shareResult.textContent = 'merge produced noise — the shares do not belong together.';
    return;
  }
  recoveredSecret = new TextDecoder('utf-8').decode(merged);
  shareResult.classList.add('good');
  shareResult.textContent = 'relic resonates — the chest awaits.';
  chestHint.textContent = 'click to claim';
}

/* ---------- stage 3: the chest ---------- */

chest.addEventListener('click', () => {
  if (chest.dataset.open === 'true') return;
  if (!recoveredSecret) {
    chestHint.textContent = 'sealed — merge the three shares first';
    chest.animate(
      [{ transform: 'translate(-50%,-42%) scale(1)' }, { transform: 'translate(-50%,-42%) scale(.96)' }, { transform: 'translate(-50%,-42%) scale(1)' }],
      { duration: 300 }
    );
    return;
  }
  chest.dataset.open = 'true';
  chestHint.textContent = 'the archive remembers';
  treasureCode.textContent = recoveredSecret;
  submitStrip.classList.add('show');
});

treasureCode.addEventListener('click', (e) => {
  e.stopPropagation();
  if (!recoveredSecret) return;
  const flash = treasureCode.textContent;
  navigator.clipboard?.writeText(recoveredSecret).catch(() => {});
  treasureCode.textContent = 'copied';
  setTimeout(() => { treasureCode.textContent = flash; }, 900);
});

clearBtn.addEventListener('click', () => {
  shareInputs.forEach(i => { i.value = ''; });
  shareResult.className = 'share-result';
  shareResult.textContent = '';
  recoveredSecret = null;
  if (chest.dataset.open === 'true') {
    chest.dataset.open = 'false';
    treasureCode.textContent = '';
    chestHint.textContent = 'click to open';
    submitStrip.classList.remove('show');
  }
});

mergeBtn.addEventListener('click', mergeShares);
shareInputs.forEach(i => i.addEventListener('keydown', e => { if (e.key === 'Enter') mergeShares(); }));

// background score (suite.py render, LSB hint embedded). Browsers block
// autoplay with sound, so the first user gesture starts playback.
const bgm = document.getElementById('bgm');
const ppBtn = document.getElementById('pp-btn');
const stopBtn = document.getElementById('stop-btn');
const seek = document.getElementById('seek');
const vol = document.getElementById('vol');
const tCur = document.getElementById('t-cur');
const tDur = document.getElementById('t-dur');
// volume: 100% until the listener changes it; remembered across visits
const savedVol = parseInt(localStorage.getItem('bgm-vol') ?? '100', 10);
vol.value = Number.isFinite(savedVol) ? Math.max(0, Math.min(100, savedVol)) : 100;
bgm.volume = vol.value / 100;
vol.style.setProperty('--fill', vol.value + '%');

const fmt = s => {
  s = Math.max(0, Math.floor(s || 0));
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
};
function syncPlayer() {
  if (bgm.duration) {
    tDur.textContent = fmt(bgm.duration);
    if (document.activeElement !== seek) {
      seek.value = Math.round((bgm.currentTime / bgm.duration) * 1000);
      seek.style.setProperty('--fill', (seek.value / 10) + '%');
    }
  }
  tCur.textContent = fmt(bgm.currentTime);
  ppBtn.innerHTML = bgm.paused ? '&#9654;' : '&#10074;&#10074;';
}
bgm.addEventListener('timeupdate', syncPlayer);
bgm.addEventListener('loadedmetadata', syncPlayer);
bgm.addEventListener('play', syncPlayer);
bgm.addEventListener('pause', syncPlayer);
// commit the seek once on release — firing currentTime on every 'input'
// tick during a drag makes the decoder seek-storm and jump back to start
seek.addEventListener('input', () => {
  seek.style.setProperty('--fill', (seek.value / 10) + '%');
});
seek.addEventListener('change', () => {
  if (bgm.duration) bgm.currentTime = (seek.value / 1000) * bgm.duration;
});
vol.addEventListener('input', () => {
  bgm.volume = vol.value / 100;
  vol.style.setProperty('--fill', vol.value + '%');
  localStorage.setItem('bgm-vol', vol.value);
});
ppBtn.addEventListener('click', () => {
  if (bgm.paused) bgm.play().catch(() => {});
  else bgm.pause();
});
stopBtn.addEventListener('click', () => { bgm.pause(); bgm.currentTime = 0; });
function startBgm(e) {
  // clicks on the player itself must not auto-start — the button handlers own those
  if (e && e.target && e.target.closest && e.target.closest('#media-player')) return;
  if (bgm.paused) bgm.play().catch(() => {});
  window.removeEventListener('pointerdown', startBgm);
  window.removeEventListener('keydown', startBgm);
}
window.addEventListener('pointerdown', startBgm);
window.addEventListener('keydown', startBgm);

/* ---------- per-load decoy scatter ----------
   Share C is read from the 20 prime-indexed cells (rows {2,3,5,7}
   x cols {2,3,5,7,11}, 1-based) — those positions are load-bearing,
   their values must never move. Every other cell is shuffled fresh
   on each visit so the decoys never sit in the same places twice. */
(function scatterDecoys() {
  const PRIME_ROW_IDX = new Set([1, 2, 4, 6]);     // data rows 2,3,5,7
  const PRIME_COL_IDX = new Set([1, 2, 4, 6, 10]); // cols 2,3,5,7,11
  const rows = [...grid.querySelectorAll('tr')].slice(1); // skip header
  const free = [];
  rows.forEach((tr, ri) => {
    [...tr.querySelectorAll('td')].forEach((td, ci) => {
      if (!(PRIME_ROW_IDX.has(ri) && PRIME_COL_IDX.has(ci))) free.push(td);
    });
  });
  const vals = free.map(td => td.textContent);
  for (let i = vals.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [vals[i], vals[j]] = [vals[j], vals[i]];
  }
  free.forEach((td, i) => { td.textContent = vals[i]; });
})();

wireGrid();
