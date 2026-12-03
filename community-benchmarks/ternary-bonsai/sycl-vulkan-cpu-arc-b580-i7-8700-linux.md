# Intel Arc B580 12 GB + Core i7-8700 — Ternary Bonsai 1, Linux

## Summary

Completed native `llama-bench` measurements, five timed repetitions per test, using PrismML release `prism-b12220-41c86f7`. CPU and Vulkan use release binaries; SYCL/XMX use an unmodified source build of that same released commit. XMX is an environment profile of the same binary, not speculative decoding.

| Size | GGUF packing | Backend/profile | PP512 t/s (mean ± SD) | TG128 t/s (mean ± SD) |
|---|---|---|---|---|
| 1.7B | PQ2_0 | CPU (6 threads) | 71.6962 ± 0.4327 | 33.7039 ± 0.4491 |
| 1.7B | PQ2_0 | SYCL baseline | 2593.0457 ± 14.8912 | 208.5388 ± 1.6011 |
| 1.7B | PQ2_0 | SYCL XMX (released commit) | 2686.0296 ± 9.9761 | 226.2190 ± 1.6623 |
| 1.7B | PQ2_0 | Vulkan baseline | 1592.8593 ± 62.2601 | 110.3928 ± 0.1351 |
| 4B | PQ2_0 | CPU (6 threads) | 21.0544 ± 0.0539 | 19.8959 ± 0.0415 |
| 4B | PQ2_0 | SYCL baseline | 1237.5114 ± 2.7976 | 150.9215 ± 0.4365 |
| 4B | PQ2_0 | SYCL XMX (released commit) | 1285.9108 ± 2.5353 | 167.4417 ± 1.0743 |
| 4B | PQ2_0 | Vulkan baseline | 787.7726 ± 24.6658 | 61.7821 ± 0.1043 |
| 8B | PQ2_0 | CPU (6 threads) | 10.4939 ± 0.0250 | 11.7473 ± 0.0066 |
| 8B | PQ2_0 | SYCL baseline | 1110.3335 ± 2.2541 | 107.9616 ± 0.0968 |
| 8B | PQ2_0 | SYCL XMX (released commit) | 1220.3101 ± 2.8295 | 128.5992 ± 0.2003 |
| 8B | PQ2_0 | Vulkan baseline | 701.9531 ± 16.9739 | 40.1021 ± 0.1331 |
| 27B | PQ2_0 | SYCL baseline | 787.1246 ± 1.6578 | 39.9880 ± 0.0075 |
| 27B | PQ2_0 | SYCL XMX (released commit) | 802.4777 ± 139.0906 | 47.5263 ± 0.5934 |
| 27B | PQ2_0 | Vulkan baseline | 402.2317 ± 6.3507 | 13.7178 ± 0.0217 |

SD is the native benchmark-reported standard deviation, not standard error. Values above round to four decimals; [sanitized native JSON](../data/arc-b580-i7-8700-linux/native-pp512-tg128.json) preserves every emitted mean/SD, all 370 timed samples, nanosecond samples, model/backend/build fields and exact invocation. The runtime `model_size` field counts model tensor bytes; on-disk file sizes and SHA256 identities are separately recorded. No MTP or drafter is exercised by these tables, including files named `-mtp`.

## Configuration

- Intel Core i7-8700: 6 cores/12 threads, AVX2, six benchmark threads; 32,505,229,312 usable RAM bytes (~30.27GiB), 16GiB swap. Memory clock/governor not recorded.
- Intel Arc B580 12 GB (Battlemage G21, ASRock subsystem1849:6021), kernel `xe`; host-facing PCIe Gen3x8. Internal bridge readings are not the host link.
- Ubuntu 26.04.1 LTS x86_64, kernel 7.0.0-44-generic; Intel GPU runtime 26.05.37020.3-1, Level Zero loader 1.28.2-2, Mesa Vulkan 26.0.8-1ubuntu0.3.
- SYCL compiler 2026.1.1, MKL 2026.1, oneTBB 2023.1, UMF 1.1. `GGML_SYCL_DNN=OFF`; no oneDNN W8A8 path is claimed. Existing clocks/power limits were not changed.
- CPU `-ngl 0`; GPUs `-ngl 99`; flash attention on, q4_0 K/V, batch2048, microbatch512, threads6, pp512 and tg128 separately, repetitions5. GPU tests were serial with other models unloaded and zero visible DRM residency before/after each run; queues and foreign workloads were guarded. No profiler on these native throughput runs.

Exact runtime commit: [`41c86f7d6d0ab27c5d0529958d7ee7aa3091309f`](https://github.com/PrismML-Eng/llama.cpp/commit/41c86f7d6d0ab27c5d0529958d7ee7aa3091309f). [Configuration and asset/binary hashes](../data/arc-b580-i7-8700-linux/configuration.json); [every tested model filename, publisher revision, file size and SHA256](../data/arc-b580-i7-8700-linux/models.json).

### Model identities

| File | Official repository / pinned revision | SHA256 |
|---|---|---|
| Ternary-Bonsai-1.7B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-1.7B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-1.7B-gguf/tree/40e40ecfe50bdfab51628042b1f8f4e97f08acd0) | `de68ba48a8dacb21979915991e7741b917869d71410a370df951c0c3a237ae50` |
| Ternary-Bonsai-4B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-4B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-4B-gguf/tree/a3eb42bafe873f9686bc97486c43b72ef7d75ec8) | `829abec7eb92f5bf464762be7c9e8a45d777c714543a1474fc90cee20e698beb` |
| Ternary-Bonsai-8B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-8B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-8B-gguf/tree/c2aefbeb4b24469cd11579c3384b990404c17a30) | `1376f942aa90e60f7b570c1d81b3916fea1315ff85aa1c4d19006af68fb4b922` |
| Ternary-Bonsai-27B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-27B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-27B-gguf/tree/86e89f34c93201c3dfd5e5880fedb0022fc7e34d) | `e4781999f1997ef97ce0c58d05750835acc999d18d83ee6489ba7ac7b14cb5f6` |

## llama-bench results and commands

Only binary/model path prefixes have been normalized below. The linked native JSON contains each complete invocation, environment and raw JSON result pair; it is not a reconstructed markdown output table. Setup defaults may now select a newer build: pin the release and model revision above.

```bash
# SYCL baseline: unset only these optimization overrides in the benchmark shell.
unset GGML_SYCL_PTQ1_T2 GGML_SYCL_FA_DEC_DPAS GGML_SYCL_T2_W8A8_MIN
export ONEAPI_DEVICE_SELECTOR=level_zero:gpu
# Same Intel library versions as configuration.json; adapt installation prefixes.
export LD_LIBRARY_PATH=/opt/intel/oneapi/compiler/2026.1/lib:/opt/intel/oneapi/mkl/2026.1/lib:/opt/intel/oneapi/tbb/2023.1/lib/intel64/gcc4.8:/opt/intel/oneapi/umf/1.1/lib
```

### 1.7B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-1.7B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 1.7B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-1.7B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 1.7B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-1.7B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 1.7B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-1.7B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-4B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 8B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-8B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 8B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-8B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 8B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-8B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 8B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-8B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

## Notes and unmeasured cases

The 27B CPU attempt was interrupted and has no accepted timing; smaller CPU models completed. Group-64 Q2_0 was retained for 27B but not benchmarked. DSpark, CUDA, ROCm, Metal and MLX were not tested on this machine. Gen1 1.7B/4B/8B are text-only;27B vision was tested separately.

### Released-commit XMX versus Torchit1 development results

These measurements use released commit 41c86f7d6, with `GGML_SYCL_PTQ1_T2=all`, `GGML_SYCL_FA_DEC_DPAS=1`, and `GGML_SYCL_T2_W8A8_MIN=0` for the XMX profile. The existing [Bonsai2 Torchit1 development report](../bonsai2/sycl-arc-b580-linux.md) uses development build `b6ecc0b2d`, other hardware/OS/container/settings, and reports 1593.11±3.89pp512 /47.94±0.02tg128 for PTQ1_0. That report is preserved; its development results are not ours and are not a controlled comparison. A local build of a released commit is not an official prebuilt SYCL asset.

### Additional observations

[Separate serving, context, quality, GPU-energy and storage observations](../data/arc-b580-i7-8700-linux/observations.md) include workload/settings/limitations and raw supporting data. They are excluded from every pp512/tg128 index. CPU quality, concurrent residency/inference, distributed deployment and production qualification were not completed. Newest/largest is not established as best for every workload.
