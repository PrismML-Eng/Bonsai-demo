# Intel Arc Pro B50 (16 GB) — llama.cpp SYCL on Windows (Bonsai 2.5 27B)

Submitted 2026-11-26; b12368 A/B added 2026-12-13. All measurements on this
machine; commands and environment as listed.

## Summary

Bonsai 2.5 27B on Intel Arc Pro B50 16 GB (Arc Pro series, Xe2), Windows 11 Pro for
Workstations (build 26300), PrismML fork SYCL release packages.

### llama-bench (plain decode, no speculation)

| Model | Runtime | PP512 (t/s) | TG128 (t/s) |
|-------|---------|------------:|------------:|
| Bonsai 2 PQ2_0 | prism-b10787 | 737.06 ± 43.09 / 719.87 ± 53.17 | 25.17 ± 0.08 / 25.03 ± 0.05 |
| Bonsai 2.5 PQ2_0-mtp | prism-b10787 | 727.29 ± 33.20 | 24.22 ± 0.04 |
| Bonsai 2 PQ2_0 | prism-b12178 | 556.97 ± 19.64 / 565.43 ± 13.99 (GRAPH=1) | 22.26 ± 0.12 / 22.45 ± 0.19 (GRAPH=1) |
| Bonsai 2.5 PQ2_0-mtp | prism-b12178 | 573.30 ± 3.87 / 547.67 ± 14.71 (GRAPH=1) | 21.26 ± 0.48 / 21.35 ± 0.32 (GRAPH=1) |
| Bonsai 2.5 PQ2_0-mtp | prism-b10787 (rerun 12-13) | 692.45 ± 2.34 | 24.47 ± 0.10 |
| Bonsai 2.5 PQ2_0-mtp | prism-b12368 | 522.61 ± 1.17 / 520.61 (GRAPH=1) | 22.08 ± 0.03 / 22.06 (GRAPH=1) |

Key findings:

- **b12178 is a decode regression on this card**: −11% tg128 and −23% pp512 vs
  b10787 on the identical Bonsai 2 file. `GGML_SYCL_ENABLE_GRAPH=1` changes
  tg128 from 22.26 to 22.45 t/s (+0.19 t/s), leaving most of the regression.
- **b12368 (measured 2026-12-13) still regresses llama-bench but fixes MTP**:
  plain pp512 −24% / tg128 −10% vs a same-day b10787 rerun (GRAPH=1 no change),
  yet server MTP decode jumps from ~30 t/s (unstable, 28-45 spread) to a stable
  47-52 t/s, and the 262K-context + n-max 5 config that DEVICE_LOST-crashes
  b10787 runs fine (40.7 t/s). Verdict: b12368 for MTP serving on this card,
  b10787 if a workload is plain-decode/prefill-bound. Details below.
- **Bonsai 2.5 decodes ~4% slower than Bonsai 2 on b10787 in these runs**.
  The MTP bundle includes additional tensors, but these measurements do not
  establish the cause of the difference; llama-bench does not exercise drafting.
- **b10787 loads the 2.5 `-mtp` file fine** — the #372 Hadamard-list fix is not
  needed for this file on this build.

### Server with built-in MTP head (see Additional observations — not llama-bench)

| Config (Bonsai 2.5 PQ2_0-mtp) | decode (t/s) |
|---|---|
| plain, b10787 | 24.21 / 24.45 |
| `draft-mtp` 3, 0.1, b10787 | **30.46 / 31.87** |
| `draft-mtp` 3, 0.1 + `LLAMA_MTP_CHAIN=1`, b10787 | 32.08 / 28.65 |
| `draft-mtp` 5, 0.1 + chain, b10787 | DEVICE_LOST crash at 262K context |
| `draft-mtp` 3, 0.1, b12178 | server loads, requests fail |
| `draft-mtp` 8, 0.6 + `GGML_SYCL_T2_VGEMM_MIN=8`, b12178 | server fails to start |
| `draft-mtp` 3, 0.1, b12368 (deterministic probe) | **46.66 / 47.35 / 47.62** |
| `draft-mtp` 5, 0.1 @ 131K ctx, b12368 | 47.70 / 50.14 |
| `draft-mtp` 5, 0 + `-np 1` (chain on), b12368 | 49.86 / 51.45 |
| `draft-mtp` 3, 0.1 @ 262K ctx, b12368 | 42.79 / 43.18 |
| `draft-mtp` 5, 0.1 @ 262K ctx, b12368 | **40.29 / 40.71** (config that crashes b10787) |

**Recommended runtime for MTP serving on this B50: b12368**, using
`--spec-type draft-mtp --spec-draft-n-max 3 --spec-draft-p-min 0.1` as the
starting configuration. The December probes report 46.66–47.62 t/s for this
configuration and 42.79–43.18 t/s at 262K context. Other tested MTP settings
reach 51.45 t/s; these are short-prompt measurements, not full-context throughput.

The earlier b10787 recommendation is superseded for MTP serving. Its faster
plain prefill/decode remains a workload-specific comparison. The b12368
n-max 5 test at 262K completed without the earlier DEVICE_LOST crash; the
original failure's cause was not established. Chain drafts engaged with
`-np 1 --spec-draft-p-min 0`, but showed no clear advantage in these probes.

## Configuration

- Models:
  - `Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf` from `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`
    (7,492,338,944 bytes, sha256 `ededc9fc0a8a6a8dd30914d107b2d2ce7674d789f1d05a1a481f240609aa6c23`
    — matches the HF `X-Linked-ETag`)
  - `Ternary-Bonsai-2-27B-PQ2_0.gguf` from `prism-ml/Ternary-Bonsai-2-27B-gguf`
    (7,206,168,928 bytes, sha256 `3907dc1658db1f78a9826bf8d5bcb8dc65db0d466388937af57f2294fae62ec1`)
- llama.cpp: PrismML fork release packages, Windows x64 SYCL (overlaid on the CPU
  package from the same release):
  - `prism-b10787-73bfe6c` (build 10787, commit `73bfe6cc4`)
  - `prism-b12178-03ec600` (build 12178, commit `03ec60072`)
  - `prism-b12368-cefef7c` (build 12368, commit `cefef7c9d`; win-cpu-x64.zip
    sha256 `5d2ce39f…270a363`, win-sycl-x64.zip sha256 `cb7f0e42…5eac698d5`
    — both match the release API digests)
- OS: Windows 11 Pro for Workstations 10.0.26300; GPU driver 32.0.101.8976
- GPU: Intel Arc Pro B50 16 GB (Level Zero device 0, driver 1.15.39183+4; the iGPU
  Iris Xe is device 1 and unused). CPU: 13th Gen Intel Core i9-13900H, 64 GB RAM.
- llama-bench flags: `-ngl 99 -fa 1`, default KV (f16), default context, 5
  repetitions. No mmproj involved.
- Fork environment switches (identical for every run):
  `GGML_SYCL_PTQ1_T2=all`, `GGML_SYCL_FA_DEC_DPAS=1`,
  `GGML_SYCL_FA_ONEDNN_MAX_KV=98304`, `GGML_SYCL_T2_W8A8_MIN=1024`,
  `LLAMA_ARG_SPEC_DRAFT_UBATCH=512`.
- Provenance: the original measurements were made on 2026-11-26, with the
  explicitly labeled b12368/b10787 follow-up on 2026-12-13; `±` figures are llama-bench's native mean ± stddev
  over 5 repetitions.

## llama-bench results

### b10787, Bonsai 2 PQ2_0 (baseline)

```powershell
bin\sycl\llama-bench.exe -m models\bonsai2-gguf\27B\Ternary-Bonsai-2-27B-PQ2_0.gguf -p 512 -n 128 -ngl 99 -fa 1
```

| model | size | params | backend | ngl | fa | test | t/s |
|-------|-----:|-------:|---------|----:|--:|------|----:|
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.70 GiB | 26.90 B | SYCL | 99 | 1 | pp512 | 737.06 ± 43.09 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.70 GiB | 26.90 B | SYCL | 99 | 1 | tg128 | 25.17 ± 0.08 |

build: 73bfe6cc4 (10787)

### b10787, Bonsai 2.5 PQ2_0-mtp

```powershell
bin\sycl\llama-bench.exe -m models\bonsai25-gguf\27B\Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -p 512 -n 128 -ngl 99 -fa 1
```

| model | size | params | backend | ngl | fa | test | t/s |
|-------|-----:|-------:|---------|----:|--:|------|----:|
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.97 GiB | 27.32 B | SYCL | 99 | 1 | pp512 | 727.29 ± 33.20 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.97 GiB | 27.32 B | SYCL | 99 | 1 | tg128 | 24.22 ± 0.04 |

build: 73bfe6cc4 (10787)

### b12178, Bonsai 2 PQ2_0

```powershell
bin\sycl-b12178\llama-bench.exe -m models\bonsai2-gguf\27B\Ternary-Bonsai-2-27B-PQ2_0.gguf -p 512 -n 128 -ngl 99 -fa 1
```

| model | size | params | backend | ngl | fa | test | t/s |
|-------|-----:|-------:|---------|----:|--:|------|----:|
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.70 GiB | 26.90 B | SYCL | 99 | 1 | pp512 | 556.97 ± 19.64 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.70 GiB | 26.90 B | SYCL | 99 | 1 | tg128 | 22.26 ± 0.12 |

build: 03ec60072 (12178). With `GGML_SYCL_ENABLE_GRAPH=1`: pp512 565.43 ± 13.99,
tg128 22.45 ± 0.19.

### b12178, Bonsai 2.5 PQ2_0-mtp

```powershell
bin\sycl-b12178\llama-bench.exe -m models\bonsai25-gguf\27B\Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -p 512 -n 128 -ngl 99 -fa 1
```

| model | size | params | backend | ngl | fa | test | t/s |
|-------|-----:|-------:|---------|----:|--:|------|----:|
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.97 GiB | 27.32 B | SYCL | 99 | 1 | pp512 | 573.30 ± 3.87 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) | 6.97 GiB | 27.32 B | SYCL | 99 | 1 | tg128 | 21.26 ± 0.48 |

build: 03ec60072 (12178). First run of this pair read pp512 387.96 ± 110.33 /
tg128 20.77 ± 0.60 — a cold-start artifact, the rerun above is the steady value.
With `GGML_SYCL_ENABLE_GRAPH=1`: pp512 547.67 ± 14.71, tg128 21.35 ± 0.32.

### b12368 vs b10787 rerun, Bonsai 2.5 PQ2_0-mtp (2026-12-13)

Same-day A/B on the same model file, same env switches as above:

```powershell
bin\sycl-b12368\llama-bench.exe -m models\bonsai25-gguf\27B\Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -p 512 -n 128 -ngl 99 -fa 1
```

| runtime | build | test | t/s |
|---------|-------|------|----:|
| prism-b10787 (rerun) | 73bfe6cc4 (10787) | pp512 | 692.45 ± 2.34 |
| prism-b10787 (rerun) | 73bfe6cc4 (10787) | tg128 | 24.47 ± 0.10 |
| prism-b10787 (rerun) | 73bfe6cc4 (10787) | pp512+tg128 | 106.60 ± 0.27 |
| prism-b12368 | cefef7c9d (12368) | pp512 | 522.61 ± 1.17 |
| prism-b12368 | cefef7c9d (12368) | tg128 | 22.08 ± 0.03 |
| prism-b12368 | cefef7c9d (12368) | pp512+tg128 | 93.50 ± 0.34 |

With `GGML_SYCL_ENABLE_GRAPH=1` on b12368: pp512 520.61, tg128 22.06,
pp512+tg128 93.27 — no change. The plain-decode regression that started in
b12178 is still present in b12368 (−24% pp512, −10% tg128 vs b10787); the
b10787 rerun also shows the card's own run-to-run drift (pp512 692 vs 727 on
2026-11-26), which does not change the ordering.

## Additional observations

Server runs (kept separate from llama-bench timings per the template). Server flags:
`-c 262144 -ngl 99 -fa on -ctk q4_0 -ctv q4_0 --temp 1.0 --top-p 0.95 --top-k 20
--min-p 0 --jinja`, same env as above. Probe: one short chat request
(~50-token prompt, `max_tokens 192`, temperature 0.3), two probes per server
(cold/warm); decode rate is the server's `timings.predicted_per_second`, draft
engagement via `timings.draft_n`. These are short-prompt rates, not filled-context
measurements.

| Config | probe1 | probe2 | draft_n |
|---|---:|---:|---:|
| plain @ b10787 | 24.21 | 24.45 | — |
| draft-mtp 3, 0.1 @ b10787 | 30.46 | 31.87 | 258 / 267 |
| draft-mtp 3, 0.1 + `LLAMA_MTP_CHAIN=1` @ b10787 | 32.08 | 28.65 | 252 / 267 |
| draft-mtp 5, 0.1 + chain @ b10787 | crash | — | — |
| plain @ b12178 | 20.24 | 22.08 | — |
| draft-mtp 3, 0.1 @ b12178 | request failed | — | — |
| draft-mtp 8, 0.6 + `GGML_SYCL_T2_VGEMM_MIN=8` @ b12178 | server did not start | — | — |

b12368 rows (2026-12-13; deterministic probe: temperature 0, seed 42, Fibonacci
prompt, `max_tokens 512`; acceptance = `draft_n` vs `draft_n_accepted`):

| Config | runs (t/s) | acceptance |
|---|---|---|
| draft-mtp 3, 0.1 @ b12368 | 46.66 / 47.35 / 47.62 | 128/189 ≈ 68% |
| draft-mtp 5, 0.1 @ 131K ctx, b12368 | 47.70 / 50.14 | 200/360 ≈ 56% |
| draft-mtp 5, p-min 0 + `-np 1` (chain on), b12368 | 49.86 / 51.45 | — |
| draft-mtp 3, 0.1 @ 262K ctx, b12368 | 42.79 / 43.18 | — |
| draft-mtp 5, 0.1 @ 262K ctx, b12368 | 40.29 / 40.71 | — |

- **b12368 makes MTP on this card fast and stable**: 47-52 t/s deterministic
  (b10787's deterministic probes swung 28.2 → 45.5 run to run, median ~30).
  The b12220→b12368 qwen35 MTP chain fixes (`96dd2973`, `c9f31bb2`) plus the
  XMX compatibility layer (PR #516) are the likely cause.
- **b12368 removes the 262K crash**: n-max 5 at full 262K context (the exact
  config that DEVICE_LOST-crashes b10787) runs at 40.7 t/s. n-max 3 at 262K:
  43 t/s.
- **Chain drafts on b12368** need `-np 1` *and* `--spec-draft-p-min 0`
  (log gates: "chained drafts off: more than one sequence", "…p_min > 0").
  With both: `MTP chained drafts on (full head, host token lookups)` — but the
  rate is within noise of plain n-max 5. Not worth the single-slot restriction.
- Net recommendation on this card: **run b12368 for the MTP-on server**
  with MTP explicitly enabled; consider the b10787 comparison if a workload is dominated by
  plain prefill/decode (llama-bench-style) where b12368 is still 10-24% slower.

- The built-in MTP head works on **b10787** with no sidecar and no conversion:
  `--spec-type draft-mtp` alone, `creating MTP draft context against the target
  model` in the log, `draft_n` > 0 in every response. Gain ~+26-31% decode on this
  workload.
- MTP prefill cost visible on the cold probe: prompt_ms 413 (plain) → 1429 (MTP);
  warm prompt stays ~100 ms. Consistent with the whitepaper's 2-8% prefill penalty
  being much larger on a short prompt.
- `draft-mtp` 5, 0.1 with chain crashed with `UR_RESULT_ERROR_DEVICE_LOST` at
  262K context on 16 GB with b10787. The cause was not established; n-max 3
  worked on that build, and the December b12368 n-max 5 test completed.
- b12178 regressions on this card: plain decode −11%, and the MTP path is broken
  (requests fail / server fails to start) despite `speculative decoding enabled:
  draft-mtp` in the load log. Do not use b12178 on Arc Pro B50.
- Correctness: outputs coherent on all MTP runs (qualitative); no KLD run.
- PTQ1_0 and Q2_0 were not tested; vision/mmproj was not exercised in this report.
