# NVIDIA GeForce RTX 5080 (16 GB) - CUDA / Windows

## Summary

Bonsai 2.5 27B PTQ1_0-mtp on an NVIDIA GeForce RTX 5080
(16 GB) running Windows 11 Pro, using llama.cpp build
12232 at commit f70247610.

| Format | PP512 (t/s) | TG128 (t/s) |
|---|---:|---:|
| PTQ1_0-mtp (CUDA) | 3196.40 ± 22.55 | 109.01 ± 0.44 |

The summary reflects the second benchmark session,
consisting of ten measured repetitions following a
separate warmup run. Original benchmark results are
retained below for transparency.

- Submitted by: Rye Technologies LLC
- Original benchmark date: 2026-12-09
- Follow-up benchmark date: 2026-12-10

## Configuration

- Model repository: `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`
- Model: `Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf`
- Parameters: 27.32 B
- Packing: PTQ1_0, 1.75 bpw ternary (group 128)
- Model size: 5.79 GiB
- llama.cpp:
  - Build: 12232
  - Commit: `f70247610`
  - Backend: CUDA
  - Version: 0.7.0-dev
  - Compiler: MSVC 19.44.35230.0 (Windows AMD64)
  - Installation: Prebuilt Windows CUDA release binaries
  - Binary archive: `llama-prism-b12232-f702476-bin-win-cuda-13.3-x64.zip`
  - CUDA runtime archive: `cudart-llama-bin-win-cuda-13.3-x64.zip`
  - CUDA runtime package version: 13.3
- OS: Windows 11 Pro
  - NVIDIA GPU driver: 621.47
  - CUDA driver support: 13.5
- Hardware:
  - GPU: NVIDIA GeForce RTX 5080
  - VRAM: 16 GB (16275 MiB detected by CUDA)
  - Compute capability: 12.0
  - VMM: Yes
  - CPU: Intel Core i7-10700 @ 2.90 GHz
  - RAM: 32 GB DDR4-3200
  - GPU power limit reported by nvidia-smi: 360 W
- Benchmark settings:
  - GPU layers: 99
  - Flash Attention: Enabled
  - Prompt lengths: 512, 2048
  - Generation length: 128
  - Original repetitions: 5
  - Follow-up repetitions: 10
  - Batch size: 2048
  - Micro-batch size: 512
  - CPU threads: 8
  - KV cache K: F16
  - KV cache V: F16
  - Context depth: 0
  - Split mode: Layer
  - KV cache offload: Enabled
  - Other settings: Benchmark defaults

## llama-bench Results

### Original Benchmark - 2026-12-09

Benchmark command (local paths omitted):

```powershell
llama-bench.exe -m Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa 1 -p 512,2048 -n 128 -r 5
```

| model | size | params | backend | ngl | fa | test | t/s |
|---|---:|---:|---|---:|---:|---|---:|
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | pp512 | 2962.83 ± 254.17 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | pp2048 | 3099.61 ± 71.24 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | tg128 | 99.18 ± 1.12 |

Build: `f70247610 (12232)`

### Follow-up Benchmark - 2026-12-10

Following reviewer feedback regarding PP512 variability,
a second benchmark was performed using the same model,
runtime and workload parameters, with a separate warmup
run followed by ten measured repetitions.

Warmup command:

```powershell
llama-bench.exe -m Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa 1 -p 512,2048 -n 128 -r 1
```

Measured benchmark command:

```powershell
llama-bench.exe -m Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -ngl 99 -fa 1 -p 512,2048 -n 128 -r 10 -o json
```

Results from JSON output:

| model | size | params | backend | ngl | fa | test | t/s |
|---|---:|---:|---|---:|---:|---|---:|
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | pp512 | 3196.40 ± 22.55 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | pp2048 | 3069.06 ± 123.35 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) | 5.79 GiB | 27.32 B | CUDA | 99 | 1 | tg128 | 109.01 ± 0.44 |

Build: `f70247610 (12232)`

## Benchmark Comparison

| Test | Original (t/s) | Follow-up (t/s) | Change |
|---|---:|---:|---:|
| PP512 | 2962.83 | 3196.40 | +7.88% |
| PP2048 | 3099.61 | 3069.06 | -0.99% |
| TG128 | 99.18 | 109.01 | +9.91% |

### Relative Standard Deviation

| Test | Original | Follow-up |
|---|---:|---:|
| PP512 | 8.58% | 0.71% |
| PP2048 | 2.30% | 4.02% |
| TG128 | 1.13% | 0.41% |

The follow-up benchmark demonstrated substantially lower
variability in PP512 and TG128. PP2048 exhibited increased
variability and a small reduction in average throughput.

Both benchmark sessions are retained to provide a
transparent record of observed performance. The results
do not isolate the effect of warmup from other sources
of run-to-run variation.

## Raw Benchmark Data

The complete follow-up benchmark JSON is available here:

[Raw JSON benchmark results](cuda-rtx5080-16gb-windows-retest.json)

The JSON contains all 30 measured samples, timing data,
runtime information and benchmark configuration parameters.

Personal filesystem paths have been replaced with the
model filename. No benchmark measurements have been altered.

## Additional Observations

- The production inference server was stopped before
  running the standalone benchmarks.
- The MTP model bundle was used, but speculative
  decoding was not explicitly enabled.
- Extended context and vision workloads were not tested.
- Non-MTP PTQ1_0, PQ2_0 and Q2_0 were not tested.
- Original downloaded binary and CUDA runtime ZIP archives
  were located and their filenames confirmed.
- CUDA 13.5 represents driver-reported support. The
  prebuilt CUDA runtime package is version 13.3.
- Peak VRAM, power consumption and temperatures during
  inference were not recorded.
- Detailed benchmark settings were confirmed through
  the follow-up JSON output.
- The separate warmup run is excluded from the ten
  measured follow-up repetitions.
