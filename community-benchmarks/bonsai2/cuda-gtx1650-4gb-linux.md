# NVIDIA GeForce GTX 1650 (4 GB) - CUDA / Linux

## Summary

Bonsai 2 9B, fully offloaded to the GPU, using release prism-b12368-cefef7c.
27B was not tested.

| Model | Format | PP512 (t/s) | TG128 (t/s) |
|-------|--------|------------:|------------:|
| 9B | PQ2_0 | 84.14 ± 0.85 | 32.88 ± 0.09 |

## Configuration

- Model: prism-ml/Ternary-Bonsai-2-9B-gguf, Ternary-Bonsai-2-9B-PQ2_0.gguf
- GPU, driver, VRAM: NVIDIA GeForce GTX 1650, 595.99.02, 4096 MiB
- CPU: Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz
- RAM: 7.6Gi
- OS: Ubuntu 24.04.5 LTS

## llama-bench results

```bash
./bin/cuda/llama-bench -m models/bonsai2-gguf/9B/Ternary-Bonsai-2-9B-PQ2_0.gguf -p 512 -n 128 -ngl 99 -fa 1
```

```
ggml_cuda_init: found 1 CUDA devices (Total VRAM: 3715 MiB):
  Device 0: NVIDIA GeForce GTX 1650, compute capability 7.5, VMM: yes, VRAM: 3715 MiB
The following devices will have suboptimal performance due to a lack of tensor cores:
  Device 0: NVIDIA GeForce GTX 1650
Consider compiling with CMAKE_CUDA_ARCHITECTURES=61-virtual;80-virtual and DGGML_CUDA_FORCE_MMQ to force the use of the Pascal code for Turing.
load_backend: loaded CUDA backend from ~/Desktop/BonsaiBitNet/Bonsai-demo/bin/cuda/libggml-cuda.so
load_backend: loaded RPC backend from ~/Desktop/BonsaiBitNet/Bonsai-demo/bin/cuda/libggml-rpc.so
load_backend: loaded CPU backend from ~/Desktop/BonsaiBitNet/Bonsai-demo/bin/cuda/libggml-cpu-haswell.so
| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 9B PQ2_0 - 2.13 bpw (group 128) |   2.24 GiB |     8.95 B | CUDA       |  99 |   1 |           pp512 |         84.14 ± 0.85 |
| qwen35 9B PQ2_0 - 2.13 bpw (group 128) |   2.24 GiB |     8.95 B | CUDA       |  99 |   1 |           tg128 |         32.88 ± 0.09 |

build: cefef7c9d (12368)
```
