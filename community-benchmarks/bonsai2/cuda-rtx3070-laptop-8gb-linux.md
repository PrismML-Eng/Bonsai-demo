# NVIDIA RTX 3070 Laptop - Linux CUDA

## Summary

Bonsai 2 27B on MSI Pulse GL66 12UGK, NVIDIA GeForce RTX 3070 Laptop GPU, VRAM 8GB, RAM 32GB, Ubuntu 24.05.5, using build cefef7c9d.

| Format | PP512 (t/s) | TG128 (t/s) |
|--------|------------:|------------:|
| PTQ1_0 | 611.55 ± 1.19 | 44.95 ± 0.07 |

## Configuration

- Model: `Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf`
- Model size reported by `llama-bench`: 5.79 GiB
- Parameters: 27.32 B
- Backend: CUDA
- llama.cpp build: cefef7c9d (12368)
- CUDA runtime: 12.8
- GPU: NVIDIA GeForce RTX 3070 Laptop
- GPU Driver: 595.112.07
- VRAM reported by llama.cpp: 7842 MiB
- Compute capability: 8.6
- Flash attention enabled (`-fa 1`)
- GPU layer setting: `-ngl 99`
- Prompt processing test: PP512
- Token generation test: TG128
- PQ2_0 was not tested
- Q2_0 (development) was not tested

## llama-bench results

### PQ2_0

Not tested. 

### PTQ1_0 (optional)

```
BENCH=bin/cuda/llama-bench
"$BENCH" -m models/bonsai25-gguf/27B/Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf -p 512 -n 128 -ngl 99 -fa 1
ggml_cuda_init: found 1 CUDA devices (Total VRAM: 7842 MiB):
  Device 0: NVIDIA GeForce RTX 3070 Laptop GPU, compute capability 8.6, VMM: yes, VRAM: 7842 MiB
load_backend: loaded CUDA backend from /home/tumppi/projects/Bonsai-demo/bin/cuda/libggml-cuda.so
load_backend: loaded RPC backend from /home/tumppi/projects/Bonsai-demo/bin/cuda/libggml-rpc.so
load_backend: loaded CPU backend from /home/tumppi/projects/Bonsai-demo/bin/cuda/libggml-cpu-alderlake.so
| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.79 GiB |    27.32 B | CUDA       |  99 |   1 |           pp512 |        611.55 ± 1.19 |
| qwen35 27B PTQ1_0 - 1.75 bpw ternary (group 128) |   5.79 GiB |    27.32 B | CUDA       |  99 |   1 |           tg128 |         44.95 ± 0.07 |

build: cefef7c9d (12368)
```

### Q2_0 (optional)

Not tested.
