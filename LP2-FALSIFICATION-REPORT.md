# Liber Primus Part 2 — Consolidated Falsification Report

**Status: FROZEN** — every measurable surface verified clean. Remaining
possibilities are structurally unreachable by computation (undiscovered
external pad, unreleased/dead-end stage). Passive swarm tail continues
on queued PRNG families at zero marginal cost.

**Corpus**: 55 unsolved pages, 12,956 runes (GP-29 alphabet,
kris total 13,136 = 12,956 unsolved + 180 solved LP1 tail).
**Generated**: end of active LP2 cryptanalysis campaign.
**Provenance of every number below**: `dist/LANE-MANIFEST.jsonl`
(38 rows, engine+worker sha256 pinned), `CICADA-RULEBOOK.md` (laws
[V]/[X]/[H]), `EXPERIMENTS.md` (wave log), `dist/*.json` artifacts.

---

## 1. Corpus integrity — triple-verified

| Check | Result |
|---|---|
| Master vs krisyotam rune streams | **0 diffs**, all 55 pages, rune-level |
| Third transcript (`runes in text format.txt`, 44KB) | 13,136 runes, **0 diffs** vs krisyotam; separators differ trivially (±2 `-`/`.`) |
| onion7 vs "images full" JPG sets | onion7/N.jpg ≡ full/N+17.jpg — **58/58 MD5-identical**; pixel corr = 1.000. Confirms `jpg N → seg N−17` map (32.jpg = onion7/15.jpg = seg 15, stream 3603, `&/$` at 3612 ≈ J=3611.5) |
| JPEG container metadata | all 58 JPGs: JFIF APP0 + ICC_PROFILE APP2 only. **Zero COM/EXIF/XMP/trailing data** |
| 38 unmanifested sidecars (Enhanced/Sacred-Book/Stacked/gifs/docx) | all SHA-256'd → `dist/archive_sidecar_hashes.json`; community derivative art only |
| PGP/armor inventory | 26 `.asc` files; `CicadaPG v.3301`, `GnuPG v1.4.11`, `181F01E57A35090F` — canonical set only, no alternate armor/keys/subpackets |
| pp49_51 payload | `canon_256.bin` adjudicated; AES/ChaCha/RC4/XOR+HMAC battery null (Campaign XX) |
| Archive trees (onion7/stage11/scream314/full) | `index.html` byte-identical; `decimal.txt`≡`sexagesimal.bin`; 12 contested bytes isolated to I/l·O/0 ambiguity class |

## 2. Ciphertext-level laws (measured on the 12,956-rune stream)

- **L1** IoC ≈ 0.0345 ≈ uniform → frequency-preserving ciphers (pure
  transposition, monoalphabetic) excluded.
- **L2** Doublet deficit ~0.66% vs 3.45% random — real, global anti-repeat.
- Layer-2 structure proven to be **key-advance/rejection/state-step**,
  not fixed-shift or S-box (best affine z=+0.19 ≈ zero; all 28 deltas flat).
- **LAW #9 (non-additivity, >11σ)**: any additive/Vigenère-family
  layer-1 is mathematically excluded *even with unknown keys* — LP2
  matches only per-word varying affine `a_w·p+k_w` or per-word
  permutation `π_w(p)` families.
- **R7** word-order is IID (7×7 transition χ²=47.2 vs English 188.1) —
  plaintext is shuffled-English; word boundaries real, cross-word
  adjacency meaningless. Shuffle scope unmeasurable (solved pages are
  unshuffled; ciphertext exposes only lengths/delimiters) — but
  `within_word_ll` and R6 gematria are scope-immune by construction.
- **R6** sentence-gematria watermark: GP-prime sums prime ~45% vs ~15%
  chance (z=+8.6, n=100) — order-invariant, survives R7.

## 3. Generative model — the E56w family (best current fit)

mechanism_lane-validated simulation: English GP-29 plaintext + U1
padding (p≈0.44 on L≥2) + word-shuffle + iid key + lag-5/lag-6 echoes
(E56w) + R0 spend-repair at **q=0.81** reproduces the global statistic
set; R4n filler variant also in family.

- **Echo rates book-wide uniform**: per-page estimator
  (`dist/e56w_param_fit.py`, GATE PASS vs mechanism_lane reference)
  — 0 pages |z|>3 on lag-5/lag-6/L3/L4/L5/L6T.
- **L4d anomaly RESOLVED as parameter variation**: within-word
  repeat suppression in segs 10–18 (stream ~2400–4389, jpgs 27–35
  incl. 32.jpg) = 4/1661 pairs (0.24%) vs book 0.71%; below all 23
  same-size sliding windows. Piecewise repair-q fit
  (`dist/repairq_fit.py`, 120 reps × 8 q × 2 rules): localized
  **q≈0.93–0.95** reproduces D_in at z=−0.10..+0.67 with zero other
  statistic failures → absorbed inside E56w family. Not a new
  mechanism, not an external key. Deliberate-vs-drift undecidable.
- **Window-offset decode lanes (engine v8)**: w{2740,3611,4389} ×
  {grb5rej,shuf}-exact, 2²⁶ seeds each — **all 6 COMPLETE, all null**
  (max pmax 6.05–6.85 < claim_bar 7.634; zero flagged survivors).
  Boundary-reset hypothesis dead at all three anchors.

## 4. Falsified attack families (permanent)

| Family | Coverage | Verdict |
|---|---|---|
| Classical ciphers (sub/Atbash/Vigenère/Beaufort/autokey/running-key) | solved-page templates + ~500k decryptions + 69-corpus running-key + 4,744 word-keys | closed |
| PRNG keystreams — swarm phases 1–7 tail | ~124B+ seeds cumulative; 32 manifest lanes pinned | in-flight tail only; completed cells null |
| Non-MT PRNGs (wave-90/91) | 12 families × 65k seeds × {sub,add,beau} | null |
| NIST SP 800-90 (wave-95) | Hash_DRBG-SHA256/SHA1, CTR_DRBG-AES256, SHA3/Keccak-CTR, Dual_EC_DRBG-P256 | null (×16–32k seeds each) |
| Exotic prime/keystream families (F6) | 18 families | closed null |
| Hill/GF(29) algebraic | phase-5b lanes queued/running | pending tail |
| LFSR / linear recurrence | Berlekamp–Massey L/n=0.500 | proven absent |
| CFB / stream-cipher modes | phase-7 queued | pending tail |
| Homophonic / fractionation / straddling checkerboard | wave-17 digraph expansions | closed |
| Book ciphers / gematria index keys | INTUS/prime/ordinal bindings wave-87/92 | closed for tested bindings |
| Steganography — all carriers | images/audio/MIDI/ISO/onions, OutGuess/F5/JSteg/LSB/DCT/chroma/geometry | closed |
| Transposition / anagram / route | word-length signature + positional stats | closed |
| Word-pattern / acrostic / first-letter | positional analyses | closed at measured level |
| Metapuzzle block-features | 14-block battery → GP-translit/stream-index/scaled lookups | null (this session) |
| PGP plaintexts as instructions | all 26 bodies re-read for selectors/coords | canonical messages only |
| Celestial/historical corpora | Dee SN1572, runic poems, external texts | null (prior sessions) |
| Nomenclator/codebook | covered by book-cipher + word-key sweeps; flat IoC + 29-rune alphabet argue against | effectively closed |

## 5. Adjudication infrastructure (why near-misses aren't hits)

- `dist/adjudicate_survivor.py`: panel-R36 + recovery gate +
  `within_word_ll` (positive control z=+15.3 vs null +2.1) +
  GP sentence stats + `contraction_audit` (4 pinned `'` sites,
  positive control planted) + `--stream-pos` window decoding.
- 624 adjudications → **0 hits**. Offset-stability audit: 27
  panel-pmax≥6.5 hypotheses × offsets ±1/±2 → 100% single-point
  noise, zero stable groups. Flagged-survivor calibration: 101
  tasks → 100 rejected + 1 offset-collapse fluke; cand_bar stays 5.0.

## 6. What remains (honest ceiling)

1. **Keyed polyalphabetic with unknown/long key** — LAW #9 bounds the
   algebraic form but a truly arbitrary per-position key is
   information-theoretically unreachable without a crib.
2. **OTP-class stream from an unidentified external pad** — all
   public pad sources tested null; remaining = undiscovered key
   material (deep-web AN END, unrecovered stego, private 2014
   finalist data).
3. **Unreleased/dead-end stage** — LP2 may be intentionally
   unsolvable-in-public or awaiting an external trigger.

None are computable further with current artifacts. The passive
swarm tail (~140h ETA on queued p5*/p7*/g*/r29/sh/WL lanes + Hill
phase-5b + CFB phase-7) continues at zero cost; any survivor still
passes the full adjudication gate automatically.

### 6a. cicada-ioc §81 triage (their reopen list, cross-repo)

cicada-ioc paused 2026-11-01 with "1.24B decoder tests, 46/76 lanes
null". Their §81 reopen conditions vs our coverage:

| §81 item | Status here |
|---|---|
| New scans/page/transcription correction | **CLOSED** — 3 independent transcriptions 0-diff; 58/58 JPG MD5-verified; JPEG markers clean |
| Claimed decryption to check | N/A — none exists publicly |
| Signed message from creators | passive OSINT only |
| New z≥4 fact under K-fixed null | our L4d D_in suppression is *regional repeat-count variation* — absorbed by repair-q (q≈0.94), not a new law; does not meet their bar |
| **Decoder that reads a plant through the S count** | **UNRUN everywhere** — the S carrier is their softest law (p=0.085); no S-conditioned decoder exists in either repo. The one flagged instrument never built |
| Transposition BEFORE feedback/filler stage | **UNTESTED** — §81 excludes transposition only as *final* stage; pre-feedback transposition "leaves no adjacency trace". Genuinely open cell |
| Plaintext not English prose | **UNTESTED as a class** — every decoder scores English; LP1 contained Latin pages. A language-agnostic generator fit is unrun (their kept idea #3) |
| Key from images/page grid | partially covered — window-offset lanes null; image-derived streams §54/§66 null |
| Key material not public | external pad — unreachable |

**2026-12 probe results on the three open cells** (details in §6a notes below):

- **S-count**: POSITION-LEVEL NULL — all 11 S-pair sites extracted (stream_pos 272…12941); page#/pos/word-idx/pair-offset/word-len tuples → mod-26, GP-29, diff tests all noise (~1 S-pair/page at p=0.085 = chance). Conditioned *generator* remains the only §81 instrument never built anywhere.
- **Pre-feedback transposition**: **PROVEN BLIND SPOT** (`dist/pretrans_probe.py`) — synthetic E56w + pre-encryption permutations {pair-swap, word-reverse, block8-rev, half-rotation, global-faro} leave all 13 `measure()` bands within noise of unpermuted sim (L5 178–189 vs 184; L6T 141–155 vs 147; D_in 56–60 vs 57). Echo rates depend on within-word letter multisets, not order — lag-k equality counts are permutation-invariant in expectation. **Consequence: no seed sweep can detect this composition** — a correct key + transposition yields permuted plaintext that scores as noise under every English scorer. Framing blind spot, not a falsified family.
- **Non-English plaintext**: PARTIAL — LP2 word-length histogram vs Latin (*De Bello Gallico*, 48k words, `dist/latin_caesar.txt`): chi²=173.5 vs English chi²=214.3 — Latin marginally closer but both reject; GP-29 digraph compression is English-tuned (confounded). Old English rejected 7× harder. Decisive test = full E56w refit on non-English corpus — unrun.
- **Delimiter-gated key advance**: FLAT — adjacent-equality across `&`/`$`/`§`/`/` boundaries (n=539, 0.0074) vs interior (n=12,362, 0.0066), ratio 1.12 Poisson-consistent. Coarse probe only.
- **Keyless substitution+transposition hybrids**: **CLOSED (2026-12, `dist/anagram_lane.py`)** — built a permutation-invariant anagram-class scorer (15,055 English-word rune-multiset signatures; validation: held-out English 88.1% hit, within-word-permuted 87.0% — sees through permutation where the English scorer sees noise; random floor 1.78%). Scored all 88 keyless GP-29 sigmas {identity, 29 shifts, atbash, shift+atbash, atbash+shift} × LP2's 1,638 words (len≥4): **max hit-rate 2.32% vs ~1.8% floor — all null** (top hit +1.5σ). This closes every composition of the form `σ(permute(GP29(english)))` for boundary-preserving permutations. Scope caveat: permutations that mix runes *across* word boundaries (e.g. page-level columnar) destroy word multisets and remain untestable without the key — but such mixing would also break the observed word-length/delimiter regularity (R7), making it the least plausible variant. Feedback/echo/keystream families remain key-dependent → unreachable by any keyless test.
- **Unigram bound on ALL keyless transposition (2026-12)**: LP2 rune unigram χ² vs uniform = **26 (df 28 — perfectly flat)**; vs English-GP29 under best of 88 sigmas = 166,034. Since *any* permutation preserves the unigram multiset exactly and any monoalphabetic σ only permutes it, **every keyless `σ∘permute(plaintext)` composition is dead at ANY permutation scope** — strictly stronger than the anagram lane's boundary-preserving bound. Transposition only survives inside key-dependent (keystream/feedback) families, where it is untestable without the key.
- **Autocorrelation / Kasiski lag scan (2026-12)**: match-count vs lag for all k=1..4000 on `nc.unsolved()`: only exceedance is lag-1 z=−17.4 (the known repair-q doublet suppression); all other lags inside Bonferroni noise (max non-echo z=3.54). **No periodic, autokey-reset, or delimiter-gated key-advance signature at any lag** — corroborates cicada-ioc's `autokey_lane` (1,464 stateful procedures incl. §-skeleton resets, all null) and `period5_mixture` (per-word period-5 key model, null).
- **Dot-marker translation lock (2026-12, `dist/dot_lock_5p.py` → `dist/dot_lock_5p_results.json`)**: full-corpus dot census on all 58 onion7 scans — only 6 pages carry the large filled-circle markers {p7:5, p23:5, p32:1, p33:3, p39:3, p56:5} plus the p49 red-10-dot cluster (onion7/49 ≡ full jpg 66 ≡ LP2 p49, the mark preceding the 66-rune pretable span). Pairwise translation-only alignment (best shift over all point-pair candidates, symmetric Chamfer; no rotation/scale/flip) on {7,23,33,39,56}: residuals 53.8–130.4 px, mean S=116.6 px — dots do **not** coincide under translation (a shared template would sit within ~one dot diameter ≈35–70 px). Nulls: centroid-jitter p=0.27, random 5-page draws from dot-bearing pages p=0.17, cross-page overlap count (τ=42 px) obs 5 vs null mean 5.6 p=0.85; uniform-random floor beaten trivially (dots are margin/layout-constrained, not a motif). 6-page variant incl. p49 10-dot: S=123.8 px, same flat. **CLOSED-null** — the "10 dots precede a non-rune block" pattern and `2228`/`721`/`Scale 757` are archived as page-layout/staff-overlay artifacts; per the hard falsification gate they are discarded as key/mask candidates and no pitch-mask sweep is opened.
- **Derived-vector hash-lock probe**: **FLAT (2026-12, `dist/hashlock_probe.py`)** — 14 deterministic vectors built from non-cryptographic archive surfaces {canon_256.bin 9 contested I/l·O/0 bytes (sha 8bd44d97…), mask-as-bits, red-ink census (r_p counts, per-image red_px, dot-block counts, red numerals 1-5/3299), page/word/segment rune counts mod 29, S-site page+pos gaps} slid against all 12,956 `nc.unsolved()` positions under 3 correlation modes {identity, constant-difference (Vigenère-reuse), first-difference}. All maxima sit inside multiple-testing binomial noise (e.g. m=75 vector: T1 max 10 vs expected-max ≈9.2). No derived surface produces non-random autocorrelation — delimiter/layout counts, red-ink geometry, ambiguity mask, and S-site gaps are all confirmed non-key material.
- **pp49–51 payload radix check (2026-12, `dist/pp4951_b60_check.py`)**: the 512-hex blob is confirmed a **1:1 base-60→byte conversion** of the 256 page tokens — re-parsed the scream314 transcription (jpg 66/67/68 = LP2 pp49/50/51): exactly 80+104+72=256 tokens, zero malformed, **zero `f` glyphs**, and the rebuilt `v(d0)*60+v(d1)` stream matches `canon_256.hex` **256/256 bytes** (vs the page's own `dec` column 247/256 — the 9 diffs are the documented contested cells settled from page images). Base-59 re-pack (alphabet minus `f`, `v(d0)*59+v(d1)`): also 0 out-of-range values, but **every byte changes** (g–x revalue down one) — statistics are indistinguishable noise under both readings: entropy 7.170 bits/B both, printable 40.2% vs 41.0% (uniform ≈37%), adjacent-repeat 0.000, longest ASCII run 5, **no magic headers** (PK/PNG/PDF/ELF/gzip/JPEG/SQLite/Salted__ all absent). No trailer/MAC room: the token tables are exactly 256 tokens with nothing after. **Verdict: conversion confirmed, content remains uniform noise** — the payload is a real encoded object but carries no visible structure under either radix; consistent with Campaign XXI's null cipher batteries. Not a hash (fixed 256-byte width ≠ any digest), not a key surface — logged, no sweep opened.

**Accounting basis (freeze tag)**: `176.6B` = sum of seed ranges over
done chunks + in-flight part-seeds in `dist_state.json` (26,507
chunks, 444.3B total planned seed-space across all lane families);
`dist_results.jsonl` = append-only report log (grows during tail);
`LANE-MANIFEST.jsonl` 38 rows separates completed cells
(CLOSED-null window lanes tagged) from the still-draining swarm tail —
the tail is PASSIVE telemetry, never part of the frozen verdict.

## 7. Reproduction index

Freeze tag (no git repo — content hashes are the commit-equivalent;
all hashes sha256/32hex, computed at freeze time):

- `LANE-MANIFEST.jsonl` sha256 `6773136fe0711005813eed9acd368a7c`
  (38 rows: 32 legacy + 6 window-lane CLOSED-null)
- `dist_results.jsonl` sha256 `0f41de33ecd6fe1f421a051faf6b1858`
  (22,813 report lines at freeze; file grows — passive tail appends)
- `dist_state.json` sha256 `53380f1496e2ef5bc835be44b6824880`
  (26,507 chunks: 10,540+ done at freeze snapshot, tail pending)
- `LP2-FALSIFICATION-REPORT.md` self-hash `410f40f56c423223e63f94179706f9cd`
  (pre-tag content; this section added after)
- Coordinator: `dist/coordinator.py` — `mask_email()` live on
  `/state`,`/workers` (verified post-restart); raw email only via
  token-auth `/me`. Engine v8 binary `grind27-win64-v8.exe`
  sha256 `d7d7c77aaa4c9dae`; window engines `6d6d9b8d3c149b66` /
  `e64e78223225ed5f` / `3cda22aad1ecae61`.

- Laws & hypotheses: `CICADA-RULEBOOK.md`
- Wave log: `EXPERIMENTS.md`
- Lane ledger: `dist/LANE-MANIFEST.jsonl`
- Adjudications: `dist/ww_adjudications.jsonl`,
  `dist/offset_adjudications.jsonl`, `dist/near_miss_adjudications.jsonl`
- Estimators: `dist/e56w_param_fit.py` → `.json`,
  `dist/repairq_fit.py` → `.json`
- Sidecar hashes: `dist/archive_sidecar_hashes.json`
- Block features: `dist/block_features.json`
- Community corpus: `external/` (Dukotah ledger, cicada-ioc,
  solvers, krisyotam transcription)
