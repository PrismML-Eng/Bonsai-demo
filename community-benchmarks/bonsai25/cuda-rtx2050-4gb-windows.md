#  NVIDIA GeForce RTX 2050 (4 GB) - CUDA + CPU

## Summary

Bonsai 2.5 27B on **ThinkPad neo 14** with **NVIDIA GeForce RTX 2050 (4 GB)** running **Windows**, using **release [prism-b12232-f702476](https://github.com/PrismML-Eng/llama.cpp/releases/tag/prism-b12232-f702476)** built at **commit [f702476](https://github.com/PrismML-Eng/llama.cpp/commit/f70247610e588c7f843349f769c9a6fe7f683695)**.

| Format | PP512 (t/s) | TG128 (t/s) |
|--------|------------:|------------:|
| PTQ1_0 (CUDA + CPU)     | 165.02 ± 2.79 | 5.29 ± 0.27 |
| PTQ1_0-mtp (CUDA + CPU) | 162.65 ± 1.86 | 4.87 ± 0.09 |
| PTQ1_0 (CUDA only)      | 25.11 ± 0.23  | 1.87 ± 0.00 |

## Configuration

- Model repository: `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`
- Model: `Ternary-Bonsai-2.5-27B-PTQ1_0.gguf`
- Parameters: 26.90B
- Packing: PTQ1_0, 1.75 bpw ternary (group 128)
- llama.cpp:
  -  release/commit: release [prism-b12232-f702476](https://github.com/PrismML-Eng/llama.cpp/releases/tag/prism-b12232-f702476) built at commit [f702476](https://github.com/PrismML-Eng/llama.cpp/commit/f70247610e588c7f843349f769c9a6fe7f683695).
  - downloaded assets:
    - `llama-prism-b12232-f702476-bin-win-cuda-13.3-x64.zip`
    - `cudart-llama-bin-win-cuda-13.3-x64.zip`
- OS: Windows 10 22H2
  - GPU Driver for NVIDIA GeForce RTX 2050: 32.0.15.9671
  - CUDA version: 13.3
- Device: ThinkPad neo 14
  - GPU: NVIDIA GeForce RTX 2050, compute capability 8.6, VMM: yes, VRAM: 4095 MiB
  - CPU: 12th Gen Intel(R) Core(TM) i7-12700H 2.30 GHz
  - RAM size: 16 GB
  - RAM speed: 6400 MHz
- Overrides:
  - Number of GPU layers: **`-ngl 42` used for (CUDA + CPU) result**, to use CPU for the rest 64 - 42 = 22 layers, which can't fit into VRAM.
- Power limit or tuning not changed. GPU unlock not applied.

## llama-bench Results

### PTQ1_0 (CUDA + CPU)

``` cmd
llama-bench -ngl 42 -fa 1 Ternary-Bonsai-2.5-27B-PTQ1_0.gguf
```

| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.57 GiB |    26.90 B | CUDA       |  42 |   1 |           pp512 |        165.02 ± 2.79 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.57 GiB |    26.90 B | CUDA       |  42 |   1 |           tg128 |          5.29 ± 0.27 |

### PTQ1_0-mtp (CUDA + CPU)

``` cmd
llama-bench -ngl 42 -fa 1 Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf
```

| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.79 GiB |    27.32 B | CUDA       |  42 |   1 |           pp512 |        162.65 ± 1.86 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.79 GiB |    27.32 B | CUDA       |  42 |   1 |           tg128 |          4.87 ± 0.09 |

### PTQ1_0 (CUDA only)

``` cmd
llama-bench -ngl 99 -fa 1 Ternary-Bonsai-2.5-27B-PTQ1_0.gguf
```

| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.57 GiB |    26.90 B | CUDA       |  99 |   1 |           pp512 |         25.11 ± 0.23 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.57 GiB |    26.90 B | CUDA       |  99 |   1 |           tg128 |          1.87 ± 0.00 |

---

PTQ1_0-mtp (CUDA + CPU) configuation and 2-bit packings (PQ2_0 / Q2_0) are not tested. See below.

### Additional observations

- Predictions like MTP require more resource themselves, thus won't help here.
- `-ngl 43` to `-ngl 99` don't fit in 4 GB VRAM and runs very slow, not usable. PTQ1_0's MTP variant is not tested with `-ngl 99` (CUDA only) for this reason.
- 2-bit packings and their MTP variants are not tested, but they should be slower than PTQ1_0. Their sizes are larger; also PTQ1_0 decodes faster than PQ2_0 / Q2_0 on some other stronger NVIDIA GPUs, as tested in `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`'s readme.
