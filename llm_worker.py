#!/usr/bin/env python3
"""LLM swarm judge worker — stdlib only, Python 3.8+.

Joins the LP2 glyph-adjudication panel: claims tasks from the swarm
server, shows each glyph crop + rune_chart.png to YOUR vision model
(local LM Studio, llama.cpp, or any OpenAI-compatible API), and submits
votes. Repeat until the queue drains.

Usage:
  python llm_worker.py --server https://lp2.caimeo-ai.online --name YOURTAG

Local LM Studio (default endpoint http://localhost:1234):
  python llm_worker.py --server URL --name TAG \
      --endpoint http://localhost:1234 --model qwen2.5-vl-3b-instruct

API key (OpenAI-compatible):
  python llm_worker.py --server URL --name TAG \
      --endpoint https://api.openai.com/v1 --model gpt-4o \
      --key sk-...

Flags: --once (one task then exit)  --group N not used (server-side tasking)
"""
import argparse, base64, json, os, platform, re, subprocess, sys, threading, time
import urllib.request, urllib.error, urllib.parse
from pathlib import Path

# ---------- provider presets (mirrors llm_providers.json) ----------
# --provider NAME fills endpoint + default model; key comes from --key or env.
PROVIDER_PRESETS = {
    'gemini':    {'endpoint': 'https://generativelanguage.googleapis.com/v1beta/openai/',
                  'model': 'gemini-2.5-flash', 'key_env': 'GEMINI_API_KEY'},
    'openrouter': {'endpoint': 'https://openrouter.ai/api/v1',
                   'model': 'google/gemma-4-26b-a4b:free', 'key_env': 'OPENROUTER_API_KEY'},
    'groq':      {'endpoint': 'https://api.groq.com/openai/v1',
                  'model': 'meta-llama/llama-4-scout-17b-16e-instruct', 'key_env': 'GROQ_API_KEY'},
    'cohere':    {'endpoint': 'https://api.cohere.ai/compatibility/v1',
                  'model': 'command-a-vision-07-2025', 'key_env': 'COHERE_API_KEY'},
    'zhipu':     {'endpoint': 'https://open.bigmodel.cn/api/paas/v4/',
                  'model': 'glm-4.6v-flash', 'key_env': 'ZHIPU_API_KEY'},
    'moondream': {'endpoint': 'https://api.moondream.ai/v1',
                  'model': 'moondream-2', 'key_env': 'MOONDREAM_API_KEY'},
    'github':    {'endpoint': 'https://models.github.ai/inference',
                  'model': 'openai/gpt-4o', 'key_env': 'GITHUB_TOKEN'},
    'mistral':   {'endpoint': 'https://api.mistral.ai/v1',
                  'model': 'pixtral-12b-2409', 'key_env': 'MISTRAL_API_KEY'},
    'blockrun':  {'endpoint': 'https://blockrun.ai/api/v1',
                  'model': 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
                  'key_env': None},
    'kilo':      {'endpoint': 'https://ai-gateway.kilo.ai/api/v1',
                  'model': 'nvidia/nemotron-3.5-super-vl:free',
                  'key_env': 'KILO_API_KEY'},
}

# ---------- usage tracking (shared with provider_scanner.py) ----------
_USAGE_FILE = Path(__file__).resolve().parent / 'provider_usage.json'
_usage_lock = threading.Lock()

def _record_usage(provider_id, model, prompt_tokens=0, completion_tokens=0):
    try:
        with _usage_lock:
            u = json.loads(_USAGE_FILE.read_text()) if _USAGE_FILE.exists() else {}
            now = time.gmtime()
            dh = time.strftime('%Y-%m-%dT%H', now)
            dd = time.strftime('%Y-%m-%d', now)
            for key in (dh, dd):
                b = u.setdefault(key, {}).setdefault(provider_id, {}).setdefault(
                    model, {'prompt': 0, 'completion': 0, 'calls': 0})
                b['prompt'] += prompt_tokens
                b['completion'] += completion_tokens
                b['calls'] += 1
            _USAGE_FILE.write_text(json.dumps(u))
    except Exception:
        pass

PROMPT_FALLBACK = """rune_chart.png shows 29 distinct glyph shapes labeled R00 through R28.
For each of the following images, the CENTRAL mark is a single glyph
shown with neighboring context on both sides. Identify the central
glyph by matching its shape to the chart.

Reply per image in exactly this format, one line each:
  G### | R-id | confidence (H/M/L) | alternatives | note
Stop after the last image — do not add commentary.

Rules:
- If the central mark is unclear, partially cut off, or matches no
  chart glyph, answer 'unclear/other' — do NOT force a match.
- Do not infer words or use language/context to guess identities.
- Some central marks may be dots, decoration, or partial strokes —
  answer 'unclear/other' for those.
- Use ONLY the images provided."""

PER_GLYPH_PROMPT = """rune_chart.png shows 29 glyph shapes labeled R00-R28.
The images show ONE disputed glyph site: neighboring marks for context,
and the CENTRAL mark is the glyph to identify. Match its shape to the chart.

Reply with exactly one line:
  R## | confidence (H/M/L) | short note
or 'unclear/other' if it cannot be matched. No other text."""


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# ---------- hardware detection ----------
def ram_gb():
    try:
        if os.name == 'nt':
            import ctypes
            class MEM(ctypes.Structure):
                _fields_ = [('l', ctypes.c_ulong), ('load', ctypes.c_ulong),
                            ('t', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong),
                            ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong),
                            ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong),
                            ('ae', ctypes.c_ulonglong)]
            m = MEM(); m.l = ctypes.sizeof(MEM)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.t / 2**30, 1)
        return round(os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2**30, 1)
    except Exception:
        return None


def gpu_info():
    try:
        out = subprocess.run(['nvidia-smi',
                              '--query-gpu=name,memory.total',
                              '--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=8)
        line = out.stdout.strip().splitlines()[0]
        name, mib = [p.strip() for p in line.split(',')]
        return {"name": name, "vram_gb": round(int(mib) / 1024, 1)}
    except Exception:
        return None


def recommend(hw):
    """Return (model, settings_note) for this hardware."""
    vram = (hw.get('gpu') or {}).get('vram_gb') or 0
    ram = hw.get('ram_gb') or 0
    if vram >= 20 or ram >= 64:
        return ('qwen2.5-vl-7b-instruct (or 32B if VRAM>=24GB)',
                'ctx 8192+, GPU offload max, flash attention on')
    if vram >= 5 or ram >= 16:
        return ('qwen2.5-vl-3b-instruct',
                'ctx 8192, GPU offload max, flash attention on, KV q8_0 if tight')
    if ram >= 8:
        return ('qwen2-vl-2b-instruct (GGUF ~2GB)',
                'ctx 8192, CPU offload ok — small model still fast')
    return ('moondream2 or smolvlm (GGUF ~1-2GB)',
            'ctx 4096-8192, lowest spec tier')


VISION_RE = re.compile(r'(vl|vision|llava|minicpm|moondream|internvl|smolvlm|cogvlm|idefics|qwen)', re.I)
NONCHAT_RE = re.compile(r'(embed|bge|e5-|nomic)', re.I)
PROBE_PORTS = [1234, 8080, 8000, 11434, 5000, 3000, 8081, 5001]


def _list_models(endpoint):
    """Return model ids an OpenAI-compatible/LM Studio server reports."""
    ids = []
    base = endpoint[:-3] if endpoint.endswith('/v1') else endpoint
    for url in (base + '/api/v1/models', base + '/api/v0/models',
                endpoint + '/models', base + '/models'):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read())
            for m in data.get('data', []):
                if m.get('state') and m['state'] != 'loaded':
                    continue
                mid = m.get('id') or m.get('key') or ''
                if mid:
                    ids.append(mid)
            if ids:
                return ids
        except Exception:
            continue
    return ids


def autodetect(endpoint):
    """Find a running model server + pick ANY usable chat model.
    Returns (endpoint, model_id, all_ids). If the given endpoint has no
    models, probes common local ports (LM Studio may be on a custom port)."""
    eps = [endpoint]
    host = urllib.parse.urlparse(endpoint).hostname or ''
    if host in ('localhost', '127.0.0.1', '::1'):
        for p in PROBE_PORTS:
            e = f'http://localhost:{p}/v1'
            if e.rstrip('/') != endpoint.rstrip('/'):
                eps.append(e)
    for ep in eps:
        ids = _list_models(ep)
        if not ids:
            continue
        vision = [i for i in ids
                  if VISION_RE.search(i) and not NONCHAT_RE.search(i)]
        chat = [i for i in ids if not NONCHAT_RE.search(i)]
        pick = (vision or chat or ids)[0]
        return ep, pick, ids
    return endpoint, None, []


def tier_of(model):
    m = (model or '').lower()
    if re.search(r'(gpt-|claude|gemini|grok|o1|o3|o4|qwen.*(32b|72b)|llama-?4|command-r\+)', m):
        return 'S'
    if re.search(r'(7b|8b|14b)', m):
        return 'A'
    return 'B'


# ---------- http helpers ----------
VER = '1.8.0'
UA = {'User-Agent': f'llm-swarm-worker/{VER} (+https://havoc.my.id/llm.html)'}


def jget(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def jpost(url, obj, timeout=60, headers=None):
    h = {'Content-Type': 'application/json'}
    h.update(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=json.dumps(obj).encode(), headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def fetch_img(server, path):
    req = urllib.request.Request(server + path, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return base64.b64encode(r.read()).decode()


def b64img_bytes(raw):
    return 'data:image/png;base64,' + raw


# ---------- main loop ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--server', required=True,
                    help='swarm server URL e.g. https://lp2.caimeo-ai.online')
    ap.add_argument('--name', required=True, help='your judge tag')
    ap.add_argument('--email', default='', help='contact email (optional, shown on dashboard)')
    ap.add_argument('--endpoint', default='http://localhost:1234',
                    help='OpenAI-compatible base (LM Studio default :1234)')
    ap.add_argument('--model', default='', help='model id as the endpoint knows it')
    ap.add_argument('--key', default='', help='API key if needed')
    ap.add_argument('--provider', default='',
                    choices=[''] + list(PROVIDER_PRESETS),
                    help='preset provider — fills endpoint/model/key-env')
    ap.add_argument('--once', action='store_true')
    a = ap.parse_args()

    # provider preset / env-key auto-detect: --provider NAME or a known
    # *_API_KEY env var configures endpoint+model without extra flags
    if a.provider:
        p = PROVIDER_PRESETS[a.provider]
        if not a.endpoint or a.endpoint == 'http://localhost:1234':
            a.endpoint = p['endpoint']
        if not a.model:
            a.model = p['model']
        if not a.key and p.get('key_env'):
            a.key = os.environ.get(p['key_env'], '')
        log(f'provider preset: {a.provider} -> {a.endpoint} / {a.model}')
    if not a.model and a.endpoint == 'http://localhost:1234':
        # env-key fallback: first known provider key wins — only when the
        # endpoint is still the local default (won't hijack custom endpoints)
        for pid, p in PROVIDER_PRESETS.items():
            ke = p.get('key_env')
            if ke and os.environ.get(ke):
                a.endpoint = p['endpoint']
                if not a.key:
                    a.key = os.environ[ke]
                a.model = p['model']
                log(f'env key detected: {ke} -> provider preset {pid}')
                break

    server = a.server.rstrip('/')
    endpoint = a.endpoint.rstrip('/')
    if not endpoint.endswith('/v1'):
        endpoint += '/v1'
    chat_url = endpoint + '/chat/completions'

    # self-update: ask the swarm server for the latest worker version;
    # if newer, overwrite this file and re-exec with the same args
    try:
        rv = jget(server + '/llm/worker_version', timeout=10).get('v', '')
        if rv and tuple(int(x) for x in rv.split('.')) > \
                tuple(int(x) for x in VER.split('.')):
            log(f'update available: v{VER} -> v{rv} — self-updating')
            req = urllib.request.Request(server + '/llm/worker.py',
                                         headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.read()
            if b'def main' in code:
                me = os.path.abspath(__file__)
                with open(me, 'wb') as f:
                    f.write(code)
                os.execv(sys.executable,
                         [sys.executable, me] + sys.argv[1:])
            log('update download failed sanity check — continuing on v' + VER)
    except Exception as e:
        log('update check skipped:', e)

    hw = {'ram_gb': ram_gb(), 'gpu': gpu_info(), 'os': platform.platform()[:80],
          'cpu': platform.processor()[:60] or os.cpu_count()}
    rec_model, rec_note = recommend(hw)
    log('hardware:', json.dumps(hw))
    log('recommended model:', rec_model)
    log('settings:', rec_note)
    if not a.model:
        ep2, det, allm = autodetect(endpoint)
        if det:
            endpoint = ep2 if ep2.endswith('/v1') else ep2 + '/v1'
            chat_url = endpoint + '/chat/completions'
            a.model = det
            log(f'auto-detected model: {a.model} @ {endpoint}')
        elif allm:
            a.model = allm[0]
            log('using first listed model:', a.model)
        else:
            a.model = rec_model.split(' ')[0]
            log('NO model server found on any probed port — is LM Studio')
            log('/Bionic running with a model loaded and Server started?')
            log('falling back to model id:', a.model)
    else:
        log('using model id:', a.model)

    # register with the panel
    jpost(server + '/llm/worker', {
        'name': a.name, 'model': a.model, 'tier': tier_of(a.model),
        'v': VER, 'hw': hw, 'endpoint': endpoint, 'email': a.email})
    log(f'registered as judge: {a.name} (worker v{VER})')

    # heartbeat — keeps the judge 'working'/green on the dashboard even
    # while a slow local model is mid-inference between submits
    def heartbeat():
        while True:
            try:
                jpost(server + '/llm/worker', {
                    'name': a.name, 'model': a.model, 'tier': tier_of(a.model),
                    'v': VER, 'hw': hw, 'endpoint': endpoint,
                    'email': a.email}, timeout=15)
            except Exception:
                pass
            time.sleep(60)
    threading.Thread(target=heartbeat, daemon=True).start()

    hdrs = {'Authorization': f'Bearer {a.key}'} if a.key else None
    voted = 0
    consec_fail = 0
    while True:
        try:
            cl = jget(f'{server}/llm/claim?name={urllib.parse.quote(a.name)}'
                      f'&model={urllib.parse.quote(a.model or "")}',
                      timeout=30)
        except Exception as e:
            log('claim error:', e); time.sleep(15); continue
        task = cl.get('task') if 'task' in cl else (cl if cl.get('task_id') else None)
        if not task:
            if a.once:
                break
            log('queue empty for now — retry in 30s')
            time.sleep(30)
            continue
        tid = task['task_id']
        kind = task.get('kind') or 'glyph'
        gids = task.get('glyphs') or []
        log(f'claimed {tid} [{kind}]: {task.get("slug") or ", ".join(gids)}')

        if kind == 'hypothesis':
            # phase-2 text task: no images, proposals -> ledger
            content = [{'type': 'text',
                        'text': task.get('prompt') or 'Propose cipher hypotheses.'}]
        elif kind == 'extract':
            # phase-3 image task: labeled images + free-form catalog -> ledger
            content = [{'type': 'text',
                        'text': task.get('prompt') or 'Describe the image.'}]
            for label, ipath in (task.get('images') or {}).items():
                content.append({'type': 'text', 'text': f'--- {label} ---'})
                content.append({'type': 'image_url',
                                'image_url': {'url': 'data:image/png;base64,'
                                              + fetch_img(server, ipath)}})
        else:
            # build chat payload: chart + each crop, labelled
            chart_b64 = fetch_img(server, task['chart'])
            glyph_imgs = {}
            content = [{'type': 'text', 'text': task.get('prompt') or PROMPT_FALLBACK}]
            content.append({'type': 'image_url',
                            'image_url': {'url': 'data:image/png;base64,' + chart_b64}})
            for g in gids:
                content.append({'type': 'text', 'text': g})
                im = fetch_img(server, task['images'][g])
                glyph_imgs[g] = im
                content.append({'type': 'image_url',
                                'image_url': {'url': 'data:image/png;base64,' + im}})

        body = {'model': a.model,
                'messages': [{'role': 'user', 'content': content}],
                'temperature': 0.3, 'max_tokens': 1200}
        t0 = time.time()
        try:
            resp = jpost(chat_url, body, timeout=3600, headers=hdrs)
            text = resp['choices'][0]['message']['content']
            u = resp.get('usage') or {}
            if u:
                host = urllib.parse.urlparse(endpoint).hostname or endpoint
                _record_usage(host, a.model,
                              u.get('prompt_tokens', 0),
                              u.get('completion_tokens', 0))
        except Exception as e:
            log(f'{tid}: model call failed: {e} — releasing claim')
            try:
                jpost(server + '/llm/release',
                      {'name': a.name, 'task_id': tid}, timeout=30)
            except Exception:
                pass
            consec_fail += 1
            if consec_fail >= 3:
                log('*** 3 failures in a row — is your model server running?')
                log('*** LM Studio/Bionic: load a VL model, Developer tab -> Start Server')
                log('*** retrying in 120s')
                time.sleep(120)
            elif a.once:
                break
            else:
                time.sleep(10)
            continue
        consec_fail = 0
        log(f'{tid}: model replied in {time.time()-t0:.0f}s')

        if kind in ('hypothesis', 'extract'):
            # proposals = substantive lines, stripped of list markers
            props = []
            for line in text.splitlines():
                s = re.sub(r'^\s*(?:[-*•]|\d+[.)])\s*', '', line).strip()
                if len(s) > 20:
                    props.append(s[:600])
            props = props[:40]
            payload = {'name': a.name, 'task_id': tid, 'model': a.model, 'v': VER,
                       'proposals': props}
            empty = not props
        else:
            # parse "G### | R-id | conf | alts | note"
            votes = {}
            for line in text.splitlines():
                m = re.match(r'\s*(G\d{3})\s*\|\s*([^|]+)\|\s*([^|]*)\|\s*([^|]*)\|\s*(.*)', line)
                if m:
                    votes[m.group(1)] = {'r': m.group(2).strip(),
                                         'conf': m.group(3).strip()[:4],
                                         'alts': m.group(4).strip(),
                                         'note': m.group(5).strip()[:160]}
            missing = [g for g in gids if g not in votes]
            if missing:
                log(f'{tid}: no parseable line for {missing} — submitting what we have')
            # rescue: retry missed glyphs one-per-call — small models
            # often can't handle 6 images at once
            if missing:
                log(f'{tid}: per-glyph rescue for {missing}')
                for g in missing:
                    try:
                        c2 = [{'type': 'text', 'text': PER_GLYPH_PROMPT},
                              {'type': 'image_url', 'image_url':
                               {'url': 'data:image/png;base64,' + chart_b64}},
                              {'type': 'text', 'text': g},
                              {'type': 'image_url', 'image_url':
                               {'url': 'data:image/png;base64,' + glyph_imgs[g]}}]
                        r2 = jpost(chat_url, {
                            'model': a.model,
                            'messages': [{'role': 'user', 'content': c2}],
                            'temperature': 0.1, 'max_tokens': 120},
                            timeout=3600, headers=hdrs)
                        t2 = r2['choices'][0]['message']['content']
                    except Exception as e:
                        log(f'{tid}/{g}: rescue call failed: {e}')
                        continue
                    m = re.search(r'R(\d{2})\b', t2)
                    votes[g] = {'r': ('R' + m.group(1)) if m else 'unclear/other',
                                'conf': '', 'alts': '',
                                'note': 'rescue: ' + re.sub(r'\s+', ' ', t2)[:100]}
                    log(f'{tid}/{g}: rescue -> {votes[g]["r"]}')
            payload = {'name': a.name, 'task_id': tid, 'model': a.model, 'v': VER,
                       'votes': votes}
            empty = not votes
        if empty:
            # model replied but produced zero parseable votes — don't burn
            # the task slot; release it and back off like a model failure
            log(f'{tid}: 0 parseable votes — raw reply was: {text[:160]!r}')
            try:
                jpost(server + '/llm/release',
                      {'name': a.name, 'task_id': tid}, timeout=30)
            except Exception:
                pass
            consec_fail += 1
            if consec_fail >= 3:
                log('*** model is not following the reply format — try a')
                log('*** different VL model or check LM Studio logging')
                log('*** retrying in 120s')
                time.sleep(120)
            elif a.once:
                break
            else:
                time.sleep(30)
            continue
        try:
            jpost(server + '/llm/submit', payload, timeout=30)
            n_sub = len(props) if kind in ('hypothesis', 'extract') else len(votes)
            voted += n_sub
            log(f'{tid}: submitted {n_sub} ' +
                ('proposals' if kind in ('hypothesis', 'extract') else 'votes') +
                f' (total {voted})')
        except Exception as e:
            log(f'{tid}: submit failed: {e}')
        if a.once:
            break


if __name__ == '__main__':
    main()
