# Intel Arc B580 12 GB + Core i7-8700 — Ternary Bonsai 2.5, Linux

## Summary

Completed native `llama-bench` measurements, five timed repetitions per test, using PrismML release `prism-b12220-41c86f7`. CPU and Vulkan use release binaries; SYCL/XMX use an unmodified source build of that same released commit. XMX is an environment profile of the same binary, not speculative decoding.

| Size | GGUF packing | Backend/profile | PP512 t/s (mean ± SD) | TG128 t/s (mean ± SD) |
|---|---|---|---|---|
| 27B | PQ2_0 | CPU (6 threads) | 2.7273 ± 0.0042 | 3.1987 ± 0.0037 |
| 27B | PQ2_0 | SYCL baseline | 755.2914 ± 0.8089 | 38.2752 ± 0.0169 |
| 27B | PQ2_0 | SYCL XMX (released commit) | 980.1801 ± 1.6144 | 46.3269 ± 0.0202 |
| 27B | PQ2_0 | Vulkan baseline | 369.8616 ± 6.2560 | 12.4995 ± 0.0152 |
| 27B | PTQ1_0 | SYCL baseline | 756.5902 ± 0.8277 | 38.2733 ± 0.0062 |
| 27B | PTQ1_0 | SYCL XMX (released commit) | 979.8758 ± 0.9168 | 46.3272 ± 0.0203 |
| 27B | PTQ1_0 | Vulkan baseline | 279.6700 ± 2.0576 | 28.0251 ± 0.0759 |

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
| Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf | [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) | `e0fc5f3d47b9c926d52677d303b19df356a2376614b3e1cb9973865fc04ca431` |
| Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf | [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) | `ededc9fc0a8a6a8dd30914d107b2d2ce7674d789f1d05a1a481f240609aa6c23` |

## llama-bench results and commands

Only binary/model path prefixes have been normalized below. The linked native JSON contains each complete invocation, environment and raw JSON result pair; it is not a reconstructed markdown output table. Setup defaults may now select a newer build: pin the release and model revision above.

```bash
# SYCL baseline: unset only these optimization overrides in the benchmark shell.
unset GGML_SYCL_PTQ1_T2 GGML_SYCL_FA_DEC_DPAS GGML_SYCL_T2_W8A8_MIN
export ONEAPI_DEVICE_SELECTOR=level_zero:gpu
# Same Intel library versions as configuration.json; adapt installation prefixes.
export LD_LIBRARY_PATH=/opt/intel/oneapi/compiler/2026.1/lib:/opt/intel/oneapi/mkl/2026.1/lib:/opt/intel/oneapi/tbb/2023.1/lib/intel64/gcc4.8:/opt/intel/oneapi/umf/1.1/lib
```

### 27B PQ2_0 — CPU (6 threads)

```bash
bin/cpu/llama-bench -m models/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -ngl 0 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PQ2_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PTQ1_0 — SYCL baseline

```bash
bin/sycl/llama-bench -m models/Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PTQ1_0 — SYCL XMX (released commit)

```bash
GGML_SYCL_PTQ1_T2=all GGML_SYCL_FA_DEC_DPAS=1 GGML_SYCL_T2_W8A8_MIN=0 \
bin/sycl/llama-bench -m models/Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

### 27B PTQ1_0 — Vulkan baseline

```bash
bin/vulkan/llama-bench -m models/Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa on -ctk q4_0 -ctv q4_0 -ub 512 -b 2048 -p 512 -n 128 -r 5 -t 6 -o json
```

## Notes and unmeasured cases

PTQ1_0 CPU was interrupted and is excluded; PQ2_0 CPU completed five repetitions. Q2_0 and alternative speculative drafters were not tested. The built-in MTP head is unused in native `llama-bench`; serving MTP is a separate workload below.

### Released-commit XMX versus Torchit1 development results

These measurements use released commit 41c86f7d6, with `GGML_SYCL_PTQ1_T2=all`, `GGML_SYCL_FA_DEC_DPAS=1`, and `GGML_SYCL_T2_W8A8_MIN=0` for the XMX profile. The existing [Bonsai2 Torchit1 development report](../bonsai2/sycl-arc-b580-linux.md) uses development build `b6ecc0b2d`, other hardware/OS/container/settings, and reports 1593.11±3.89pp512 /47.94±0.02tg128 for PTQ1_0. That report is preserved; its development results are not ours and are not a controlled comparison. A local build of a released commit is not an official prebuilt SYCL asset.

### Additional observations

[Separate serving, context, quality, GPU-energy and storage observations](../data/arc-b580-i7-8700-linux/observations.md) include workload/settings/limitations and raw supporting data. They are excluded from every pp512/tg128 index. CPU quality, concurrent residency/inference, distributed deployment and production qualification were not completed. Newest/largest is not established as best for every workload.
