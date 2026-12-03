# Separate serving, context, quality, vision, energy and storage observations

These workloads are excluded from all standard pp512/tg128 tables. All values were already measured; no missing or canceled experiment was rerun. The synthetic fixtures establish bounded observations, not production readiness or general accuracy. Models, source commit, compiler, driver and hardware details are in `configuration.json` and `models.json`.

## Reproduction and evidence

Run `python3 community-benchmarks/data/arc-b580-i7-8700-linux/verify.py` for independent offline recomputation from published per-trial evidence. No model or network is used. The data includes 1,095 task responses in 23 complete profiles, 13 earlier partial-profile responses (excluded from the full comparison), 290 context trials, 95 vision responses, 90 original cold/warm loads and 60 separate storage loads. Original per-file hashes are retained in `source-manifest.json` for the 4,654 referenced source artifacts; these are a subset, not a claim that every original raw file is published here. A public file manifest binds the sanitized projections.

The private project/character name in one narrative prompt and affected generated narratives is explicitly redacted. Records distinguish the original judgment key and sanitized-text hash; original raw hashes cannot be regenerated from redacted text. All machine-scored JSON/classification/tool/coding answers retain their original text. Request schemas constrain shape/types, never correct answer values.

### Released-commit SYCL build

CPU and Vulkan use the pinned official release archives named and hashed in `configuration.json`. Those small launcher hashes do not independently bind every shared library; the archive hashes and exact commit provide the release identity. The prebuilt SYCL assets required unavailable older MKL dependencies, so an unmodified build of the released source was used with the already-installed oneAPI 2026.1 stack. This recipe expresses the recorded effective build settings; path prefixes are generic. It does not install packages or alter host policy.

```bash
git clone https://github.com/PrismML-Eng/llama.cpp.git benchmark-runtime
git -C benchmark-runtime checkout 41c86f7d6d0ab27c5d0529958d7ee7aa3091309f
# Set up the documented compiler/MKL/TBB/UMF versions in your shell.
cmake -S benchmark-runtime -B build-sycl \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=icpx \
  -DCMAKE_EXE_LINKER_FLAGS=-fsycl -DGGML_SYCL=ON -DGGML_SYCL_DNN=OFF \
  -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_CURL=OFF \
  -DLLAMA_BUILD_NUMBER=12220 -DLLAMA_BUILD_COMMIT=41c86f7d6
cmake --build build-sycl --target llama-bench llama-server -j 6
```

`GGML_SYCL_DNN=OFF` is the effective option; a similarly named DNNL override is not evidence that oneDNN was used. Library selection must include UMF1.1 and `ONEAPI_DEVICE_SELECTOR=level_zero:gpu`. The optimized profile enables ternary/XMX and DPAS flash-decode switches while disabling the unavailable oneDNN W8A8 route. No separate development branch or source patch was applied.

## Server commands and sampling

Normalized common command for the quality, context and original loading studies:

```bash
bin/sycl/llama-server -m models/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf \
  -ngl 99 -c 8192 -np 1 -t 6 -b 2048 -ub 512 -fa on \
  -ctk q4_0 -ctv q4_0 --host 127.0.0.1 --port 18872 --no-webui \
  --offline --reasoning off --reasoning-max-tokens-floor 0 --spec-type none
# MTP: replace the final mode with draft-mtp, then append:
# --spec-draft-n-max 4 --spec-draft-p-min 0.1
# Combined mode: draft-mtp,ngram-mod, same draft limits.
# XMX: prefix the same three environment overrides listed in the family reports.
```

Other models substitute their exact manifest filename. Context tests vary only `-c` and matched input capacity; load tests use context 8192 and speculation off. Sampling is temperature 0, top_p 1, top_k 0, min_p 0, seed 72, repeat_penalty 1, presence_penalty 0, cache_prompt false, thinking disabled, maximum 1024 output tokens for quality. Thirteen fixed tasks cover classification/injection, JSON/escaping/source IDs, native tool/no-call, two coding functions, two summaries and short/full TTRPG narration. `quality-fixtures.json` contains the inputs/expectations and shared tool schema. Tools are recorded and never executed. Repeated deterministic prompts are repeatability checks, not independent examples.

## MTP serving — Bonsai 2.5 PQ2 MTP bundle

Medians over 13 tasks × five repetitions (65 responses per profile), with different output lengths. These are resident-model server measurements, not native tg128 or cold-start TTFT.

| Profile | Speculation | Median decode t/s | Median TTFT s |
|---|---|---|---|
| sycl-local | quality-draft-mtp,ngram-mod | 95.27 | 0.705 |
| sycl-local | quality-draft-mtp | 95.17 | 0.705 |
| sycl-local | quality-none-recovery | 37.32 | 0.661 |
| sycl-local-xmx | quality-draft-mtp | 100.28 | 0.673 |
| sycl-local-xmx | quality-none | 44.84 | 0.632 |

Positive native draft counters confirmed MTP engagement. Output text differs between modes, so quality is evaluated separately; this is not a claim of output equivalence. One long narration accepted 157/460 draft tokens and decoded at 55.56 t/s: the overall ~100t/s median is not a narrative-speed promise. Combined ngram mode adds no material benefit on this fixture set. MTP adds ~0.75–0.79GiB of VRAM in the fixed-length controls below.

## Matched context and GPU-board energy controls

Input is token ID 1000 repeated context-capacity-minus256 times, followed by exactly 128 generated tokens with EOS ignored, five repetitions per cell. This tests performance, not semantic recall. All context records, including the broader nine-model sweeps, are in `context-trials.json`. Gen 1 1.7B/4B stop at their official32K context limit; other tested sweeps extend to64K where supported.

| Configured context | XMX mode | Median decode t/s | Median request s | Median output tokens/GPU J | Peak sampled VRAM GiB | Median GPU board W |
|---|---|---|---|---|---|---|
| 512 | none | 44.99 | 3.210 | 0.331 | 7.012 | 120.49 |
| 512 | MTP | 111.21 | 1.603 | 0.671 | 7.762 | 119.10 |
| 2048 | none | 44.74 | 4.918 | 0.208 | 7.097 | 124.80 |
| 2048 | MTP | 109.23 | 3.469 | 0.300 | 7.863 | 122.82 |
| 8192 | none | 43.89 | 11.293 | 0.084 | 7.304 | 134.45 |
| 8192 | MTP | 71.41 | 10.681 | 0.090 | 8.096 | 133.38 |

Energy is the integrated Intel xe `energy1` sensor labeled `card`, not package or whole-host energy. Request windows include prefill and generation, excluding model load. CPU RAPL and whole-system power were unavailable under existing permissions; idle GPU energy during CPU tests is not CPU efficiency. Native-run energy includes loading/warmup and must not be compared to these request-only ratios. Long-prompt prefill substantially reduces MTP end-to-end gains. DRM fdinfo measures user-visible model residency and excludes inaccessible/kernel allocations.

## Quality by generation and minimum observed sizes

Five deterministic repetitions for every profile below. Classification lists correct labels/total labels across those repetitions; JSON/source, tools and coding are strict fixture passes. Summary decisions use the manual fixture rubric bound to the output ledger. A useful-summary pass does not automatically satisfy stricter source-only archival wording; causal phrasing in Gen 1 8B and Gen 2 9B remains an explicit limitation. Invalid classification JSON counts as zero machine-readable labels; schema-constrained classification is reported separately in the raw profiles.

| Model | Classification labels | JSON/source | Tools | Coding | Summaries | Short scene | Full scene |
|---|---|---|---|---|---|---|---|
| Ternary-Bonsai-8B-PQ2_0 | 55/55 | 10/15 | 10/10 | 10/10 | 10/10 | 0/5 | 0/5 |
| Ternary-Bonsai-2.5-27B-PQ2_0-mtp | 55/55 | 15/15 | 10/10 | 10/10 | 10/10 | 0/5 | 0/5 |
| Ternary-Bonsai-2-4B-PQ2_0 | 55/55 | 15/15 | 10/10 | 10/10 | 5/10 | 0/5 | 0/5 |
| Ternary-Bonsai-4B-PQ2_0 | 55/55 | 10/15 | 0/10 | 10/10 | 5/10 | 0/5 | 0/5 |
| Ternary-Bonsai-2-2B-PQ2_0 | 0/55 | 5/15 | 10/10 | 5/10 | 5/10 | 0/5 | 0/5 |
| Ternary-Bonsai-2-9B-PQ2_0 | 55/55 | 10/15 | 10/10 | 10/10 | 10/10 | 5/5 | 0/5 |
| Ternary-Bonsai-1.7B-PQ2_0 | 45/55 | 10/15 | 5/10 | 10/10 | 5/10 | 5/5 | 0/5 |
| Ternary-Bonsai-27B-PQ2_0 | 55/55 | 15/15 | 10/10 | 10/10 | 10/10 | 0/5 | 0/5 |
| Ternary-Bonsai-2-27B-PQ2_0 | 55/55 | 15/15 | 10/10 | 10/10 | 10/10 | 5/5 | 0/5 |

Smallest observed candidates depend on the fixture: Gen 1 1.7B passes the two coding functions (13 boundary cases); Gen 1 4B passes classification but lacks reliable native tool calls/source IDs. Gen 2 4B passes the broad structured/code fixtures, whereas Gen 2 2B has malformed unconstrained JSON and clamp/classification errors; schemas fix syntax, not wrong labels. Gen 2 9B is not uniformly better: JSON escaping and causal summary wording fail. Strict source-faithful incident summaries favor 27B here. Every generation fails the full narration fixture; no model is qualified as an autonomous narrator. The short narrative is mode-sensitive:2.5 XMX baseline passes while its MTP profile fails agency/ending constraints. These small synthetic tests do not establish general coding, factuality, agentic reliability or minimum production model size. CPU results are throughput only; CPU quality, concurrency and distributed qualification were canceled.

## Vision and OCR

Gen 1 1.7B/4B/8B are text-only. Gen 1 27B, all Gen 2 sizes and2.5 27B were tested with their official Q8 vision projectors. `projectors.json` identifies all six exact files, revisions and hashes; `fixtures/` contains the three measured synthetic images with exact ground truth in `vision-expected.json`. Add `--mmproj models/EXACT-PROJECTOR.gguf --image-max-tokens 2048` to the server command; use one image data URI in the chat request. Large inputs are capped at2048 image tokens here; this differs from the demo launcher’s current defaults. Inputs are a960×640 shapes/receipt, a1200×1600 OCR inventory and a rotated/resized900×1200 degraded copy.

| Model | Profile | Strict receipt pass | Clean CER median | Degraded CER median |
|---|---|---|---|---|
| Ternary-Bonsai-2.5-27B-PQ2_0-mtp | vision-none-constrained | 5/5 | — | — |
| Ternary-Bonsai-2.5-27B-PQ2_0-mtp | vision-none | 0/5 | 0.003745 | 0.011236 |
| Ternary-Bonsai-2-4B-PQ2_0 | vision-none | 0/5 | 0.007491 | 0.007491 |
| Ternary-Bonsai-2-2B-PQ2_0 | vision-none | 0/5 | 0.003745 | 0.003745 |
| Ternary-Bonsai-2-9B-PQ2_0 | vision-none | 0/5 | 0.003745 | 0.011236 |
| Ternary-Bonsai-27B-PQ2_0 | vision-none | 0/5 | 0.011236 | 0.011236 |
| Ternary-Bonsai-2-27B-PQ2_0 | vision-none | 5/5 | 0.003745 | 0.011236 |

Bare JSON validity is distinct from diagnostic field recognition. Gen 2 27B passes bare-JSON receipt5/5;2.5 recognizes the fields but fences unconstrained JSON, while its schema-constrained receipt passes5/5. Gen 2 2B achieves1/267 OCR character error on both pages, but exact identifiers still fail;2.5 yields1/267 clean and3/267 degraded. No tested model reliably reproduces every OCR identifier. Results on three synthetic images are not document-OCR certification.

## Loading and separate rotating-SAS versus NVMe study

Original loading uses five cold/warm pairs per model on rotating SAS storage, same SYCL/context 8192/speculation-off settings. `loading-trials.json` supports all nine models and native initialization/readiness medians. Cold means file-only POSIX discard advice followed by mincore0%; warm means mincore100%. There is no global cache purge, mount change, power-cycle-cold claim or production-path migration.

The subsequent independent storage study uses SHA-identical private copies of Gen 2 2B, Gen 1 8B and Gen 2.5 27B on the existing system NVMe. Both drives use ext4 (NVMe through existing LVM); no new hardware. Five loads per size/placement/cache cell,60 measured loads; excluded warm pilots prime runtime/JIT. Placement order alternates. All 60 use the same unitrace copy-profiler configuration, separate from unprofiled native throughput and original loading measurements.

| Model | SAS cold ready s | NVMe cold ready s | Cold speedup | SAS warm ready s | NVMe warm ready s |
|---|---|---|---|---|---|
| 2B | 3.347 ± 0.002 | 1.108 ± 0.000 | 3.02× | 0.933 ± 0.042 | 0.907 ± 0.000 |
| 8B | 17.620 ± 0.057 | 1.713 ± 0.000 | 10.29× | 1.136 ± 0.004 | 1.088 ± 0.045 |
| 27B | 36.748 ± 0.091 | 4.736 ± 0.002 | 7.76× | 2.710 ± 0.005 | 2.517 ± 0.000 |

Load-effective physical-read throughput (process read_bytes/readiness) is147/118/194MiB/s on SAS versus 445/1215/1509MiB/s on NVMe for 2B/8B/27B. It is not standalone sequential-drive bandwidth. Warm process reads are 0 bytes; that means RAM-cache service. Device block counters include background service I/O, with accumulated read milliseconds that may overlap. Actual completed Level Zero H2D device durations remain about 0.09/0.37/1.30s across placements; peak process HWM about 0.858/2.374/7.356GiB. Copy spans, sums/unions, all physical-read counters and RAM values are in `storage-metrics.json`. Disk reading, conversion, upload and initialization can overlap and are not additive. Timings include the same profiler in both placements; profiler overhead is not corrected.

The timing profiler is an isolated Intel unitrace build at commit `e2eb23ce468c0fff851aefe38e795e3f3f0f7699`, with L0 on and MPI/ITT/XPTI/OMP/OpenCL/Perfetto off. Command prefix: `unitrace --device-timing --host-timing --chrome-device-logging --output TRACE` followed by the identical server command above. No privileged hardware metrics or kernel/security changes were used. H2D events are selected by `zeCommandListAppendMemoryCopy(H2D)[bytes]` before readiness; overlapping intervals are unioned.

## Isolation, pre/post baselines and failure boundary

Original inference started/ended with zero visible DRM model allocations; a previously idle image service was gracefully stopped only after its empty queue and unload failed to release its framework context, then restored. The storage study kept that service running idle with constant 453.484MiB context residency. Every model teardown returned to the appropriate baseline; competing GPU jobs would abort only the experiment process.

| Window | Before/after DRM MiB | Before/after idle GPU board W | Before/after reported max GPU °C | Before/after minimum available RAM GiB |
|---|---|---|---|---|
| Unprofiled inference |0 /0 |34.040 /33.797 |49 /49 |29.095 /29.191 |
| Profiled storage |453.484 /453.484 |33.810 /34.012 |31 /32 |28.421 /28.364 |

These are observed sensor readings, not causal cooling claims. The image service remains operational; no service configuration, production model path, weights or registrations were changed. No benchmark process remains.

One original 2.5 standard-serving attempt exceeded the paging guard (~8433 pages/s versus 8192 limit) and did not clean up promptly; it is preserved as failed and excluded. Bounded own-process cleanup and private inactive-model cache advice were tightened; a fresh standard five-repeat profile passed. That does not prove long-running serving stability or establish a driver root cause. Gen 1 27B CPU and2.5 PTQ CPU were interrupted; Gen 2 27B CPU, concurrency/fleet tests, older speculative/packing ablations and unsupported hardware backends were not completed. No missing result is filled by an estimate.
