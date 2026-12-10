# NVIDIA GeForce RTX 5080 (16 GB) - CUDA / Windows

## Summary

Bonsai 2.5 27B PTQ1_0-mtp on an NVIDIA GeForce RTX 5080
(16 GB) running Windows 11 Pro, using llama.cpp build
12232 at commit f70247610.

| Format | PP512 (t/s) | TG128 (t/s) |
|---|---:|---:|
| PTQ1_0-mtp (CUDA) | 2962.83 ± 254.17 | 99.18 ± 1.12 |

- Submitted by: Rye Technologies LLC
- Website: https://ryetechnologiesllc.com
- Benchmark date: 2026-12-09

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
- OS: Windows 11 Pro
  - NVIDIA GPU driver: 621.47
  - CUDA driver support: 13.5
- Hardware:
  - GPU: NVIDIA GeForce RTX 5080
  - VRAM: 16 GB (16275 MiB detected by CUDA)
  - Compute capability: 12.0
  - VMM: Yes
  - CPU: Intel Core i7-10700K
  - RAM: 32 GB DDR4-3200
  - GPU power limit reported by nvidia-smi: 360 W
- Benchmark settings:
  - GPU layers: 99
  - Flash Attention: Enabled
  - Prompt lengths: 512, 2048
  - Generation length: 128
  - Repetitions: 5
  - Other settings: Benchmark defaults

## llama-bench Results

### PTQ1_0-mtp (CUDA)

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

## Additional Observations

- The production inference server was stopped before
  running the standalone benchmark.
- The MTP model bundle was used, but speculative
  decoding was not explicitly enabled.
- Extended context and vision workloads were not tested.
- Non-MTP PTQ1_0, PQ2_0 and Q2_0 were not tested.
- CUDA 13.5 represents driver-reported support, not
  the independently verified runtime toolkit version.
- Peak VRAM, power consumption and temperatures
  during inference were not recorded.

---

Community benchmark submitted by
[Rye Technologies LLC](https://ryetechnologiesllc.com).
