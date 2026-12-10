# Intel Arc B580 12 GB + Core i7-8700 — Ternary Bonsai 2, Linux

## Summary

Completed native `llama-bench` measurements, five timed repetitions per test, using PrismML release `prism-b12220-41c86f7`. CPU and Vulkan use release binaries; SYCL/XMX use an unmodified source build of that same released commit. The explicit XMX profile uses the same binary, without speculative decoding. The baseline can also use default XMX kernels; the profile label distinguishes the three environment overrides, not XMX availability.

| Size | GGUF packing | Backend/profile | PP512 t/s (mean ± SD) | TG128 t/s (mean ± SD) |
|---|---|---|---|---|
| 2B | PQ2_0 | CPU (6 threads) | 81.6150 ± 0.4378 | 38.0827 ± 0.0215 |
| 2B | PQ2_0 | SYCL baseline | 6865.0832 ± 11.4520 | 199.6064 ± 1.4358 |
| 2B | PQ2_0 | SYCL XMX (released commit) | 7574.7020 ± 36.1273 | 206.3821 ± 0.9460 |
| 2B | PQ2_0 | Vulkan baseline | 3199.0860 ± 21.7740 | 102.7725 ± 0.2974 |
| 4B | PQ2_0 | CPU (6 threads) | 25.1245 ± 0.0807 | 16.8768 ± 0.0137 |
| 4B | PQ2_0 | SYCL baseline | 2929.1471 ± 2.5422 | 122.4293 ± 0.1107 |
| 4B | PQ2_0 | SYCL XMX (released commit) | 3245.1065 ± 12.9812 | 139.4788 ± 0.3167 |
| 4B | PQ2_0 | Vulkan baseline | 1369.1236 ± 46.0964 | 58.6964 ± 0.1353 |
| 9B | PQ2_0 | CPU (6 threads) | 10.9229 ± 0.0335 | 10.1544 ± 0.0232 |
| 9B | PQ2_0 | SYCL baseline | 2214.0736 ± 5.3053 | 91.6763 ± 0.1467 |
| 9B | PQ2_0 | SYCL XMX (released commit) | 2701.4989 ± 13.1408 | 107.5078 ± 0.1944 |
| 9B | PQ2_0 | Vulkan baseline | 1117.1873 ± 6.6932 | 38.1025 ± 0.0648 |
| 27B | PQ2_0 | SYCL baseline | 754.0230 ± 0.9908 | 40.2415 ± 0.0188 |
| 27B | PQ2_0 | SYCL XMX (released commit) | 968.2715 ± 18.4621 | 49.2010 ± 0.0127 |
| 27B | PQ2_0 | Vulkan baseline | 364.3705 ± 3.5947 | 12.5114 ± 0.0244 |

SD is the native benchmark-reported standard deviation, not standard error. Values above round to four decimals; [sanitized native JSON](../data/arc-b580-i7-8700-linux/native-pp512-tg128.json) preserves every emitted mean/SD, all 370 timed samples, nanosecond samples, model/backend/build fields and exact invocation. The runtime `model_size` field counts model tensor bytes; on-disk file sizes and SHA256 identities are separately recorded. No MTP or drafter is exercised by these tables, including files named `-mtp`.

## Configuration

- Intel Core i7-8700: 6 cores/12 threads, AVX2, six benchmark threads; 32,505,229,312 usable RAM bytes (~30.27 GiB), 16 GiB swap. Memory clock/governor not recorded.
- Intel Arc B580 12 GB (Battlemage G21, ASRock subsystem 1849:6021), kernel `xe`; host-facing PCIe Gen3 x8. Internal bridge readings are not the host link.
- Ubuntu 26.04.1 LTS x86_64, kernel 7.0.0-44-generic; Intel GPU runtime 26.05.37020.3-1, Level Zero loader 1.28.2-2, Mesa Vulkan 26.0.8-1ubuntu0.3.
- SYCL compiler 2026.1.1, MKL 2026.1, oneTBB 2023.1, UMF 1.1. `GGML_SYCL_DNN=OFF`; no oneDNN W8A8 path is claimed. Existing clocks/power limits were not changed.
- CPU `-ngl 0`; GPUs `-ngl 99`; flash attention on, q4_0 K/V, batch 2048, microbatch 512, threads 6, pp512 and tg128 separately, repetitions 5. GPU tests were serial with other models unloaded and zero visible DRM residency before/after each run; queues and foreign workloads were guarded. No profiler on these native throughput runs.

Exact runtime commit: [`41c86f7d6d0ab27c5d0529958d7ee7aa3091309f`](https://github.com/PrismML-Eng/llama.cpp/commit/41c86f7d6d0ab27c5d0529958d7ee7aa3091309f). [Configuration and asset/binary/backend-library hashes](../data/arc-b580-i7-8700-linux/configuration.json); [every tested model filename, publisher revision, file size and SHA256](../data/arc-b580-i7-8700-linux/models.json).

### Model identities

| File | Official repository / pinned revision | SHA256 |
|---|---|---|
| Ternary-Bonsai-2-2B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-2-2B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf/tree/a6032a5089ac27e96be3a80c7b42d1ad0bd89887) | `d5f01a4ecaf49239653308ee732ad1a0c5f802c0ddb997549fc7b694c8b45928` |
| Ternary-Bonsai-2-4B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-2-4B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-4B-gguf/tree/50ebba61be85e5be07e8083db468ace0fc1bac43) | `d406b1e912c0d2a4c124ad10bf38a76ae662fdc4d24b176451403dc7b7f30409` |
| Ternary-Bonsai-2-9B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-2-9B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf/tree/82265ccc78ddaac4700286a35e9badcc32376dd9) | `7a89ab48f5038c704480f60781f9b8d4035351f5f6beb7d11fad80001fde23f9` |
| Ternary-Bonsai-2-27B-PQ2_0.gguf | [prism-ml/Ternary-Bonsai-2-27B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf/tree/839bd57023c1558945afea70a74fa83c054f35f9) | `3907dc1658db1f78a9826bf8d5bcb8dc65db0d466388937af57f2294fae62ec1` |

## llama-bench results and commands

Only binary/model path prefixes have been normalized below. The linked native JSON contains each complete invocation, environment and raw JSON result pair; it is not a reconstructed markdown output table. Setup defaults may now select a newer build: pin the release and model revision above.

```bash
# SYCL baseline: unset only these optimization overrides in the benchmark shell.
unset GGML_SYCL_PTQ1_T2 GGML_SYCL_FA_DEC_DPAS GGML_SYCL_T2_W8A8_MIN
export ONEAPI_DEVICE_SELECTOR=level_zero:gpu
# Same Intel library versions as configuration.json; adapt installation prefixes.
export LD_LIBRARY_PATH=/opt/intel/oneapi/compiler/2026.1/lib:/opt/intel/oneapi/mkl/2026.1/lib:/opt/intel/oneapi/tbb/2023.1/lib/intel64/gcc4.8:/opt/intel/oneapi/umf/1.1/lib
```

### 2B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-2-2B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 2B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-2B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 2B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-2B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 2B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2-2B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-2-4B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 4B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2-4B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 9B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-2-9B-PQ2_0.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 9B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-9B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 9B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-9B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 9B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2-9B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2-27B-PQ2_0.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

## Notes and unmeasured cases

The 27B CPU test and its PTQ1_0 ablation were not completed/run. All four sizes have PQ2_0 GPU results; 2B/4B/9B have CPU results. No group-64/Q2_0, older-generation speculative or CPU-quality results are claimed.

For the 27B Vulkan PQ2_0 decode result (12.51 t/s), see the [pinned-source packing analysis](../bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md#packing-performance-confirmed-source-paths-and-remaining-hypotheses). Vulkan has different PTQ1_0/PQ2_0 kernel paths; the matched PTQ1_0 comparison was measured only for Gen 2.5. The exact bottleneck remains unprofiled.

### Released-commit XMX versus Torchit1 development results

These measurements use released commit 41c86f7d6, with `GGML_SYCL_PTQ1_T2=all`, `GGML_SYCL_FA_DEC_DPAS=1`, and `GGML_SYCL_T2_W8A8_MIN=0` for the XMX profile. The existing [Bonsai 2 Torchit1 development report](../bonsai2/sycl-arc-b580-linux.md) uses development build `b6ecc0b2d`, other hardware/OS/container/settings, and reports 1593.11 ± 3.89 t/s pp512 / 47.94 ± 0.02 t/s tg128 for PTQ1_0. That report is preserved; its development results are not ours and are not a controlled comparison. A local build of a released commit is not an official prebuilt SYCL asset.
