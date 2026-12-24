# NVIDIA Tesla P100 16 GB - llama.cpp CUDA on Windows (Bonsai 2.5 27B)

## Summary

Bonsai 2.5 27B on one Tesla P100-PCIE-16GB (Pascal, sm_60), 24 GB system RAM, Windows 11 Pro. **Not a release build:** the PrismML fork at
commit `cefef7c9d` with a community patch for Pascal, [`prism_p100_fast.patch`](https://github.com/KorbenDallas501/Bonsai-2.5-27B-on-a-Tesla-P100/blob/main/patches/prism_p100_fast.patch).
The stock release was not measured.

| Format | PP512 (t/s) | TG128 (t/s) |
|--------|------------:|------------:|
| PQ2_0 (MTP bundle, plain inference), patched | 225.77 ± 0.09 | 36.94 ± 0.03 |

## Configuration

- Model: `Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf` from `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`, sha256 `ededc9fc0a8a6a8dd30914d107b2d2ce7674d789f1d05a1a481f240609aa6c23`
- llama.cpp: PrismML fork `cefef7c9d` + the patch, built from source with nvcc 12.9 and MSVC 2022, `-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=60 -DGGML_NATIVE=OFF` (AVX2, FMA, F16C, BMI2 on)
- OS: Windows 11 Pro (build 22621); GPU driver 582.99
- CPU: Intel Xeon E5-2630 v3
- All layers on the GPU, flash attention on, default KV cache (f16), default batch sizes and threads
- Power limit 250 W (the card's default)

## llama-bench results

### PQ2_0

Five repetitions:

```powershell
.\llama-bench.exe -m Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf -p 512 -n 128 -ngl 99 -fa 1 -r 5
```

| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) |   6.97 GiB |    27.32 B | CUDA       |  99 |   1 |           pp512 |        225.77 ± 0.09 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) |   6.97 GiB |    27.32 B | CUDA       |  99 |   1 |           tg128 |         36.94 ± 0.03 |

llama-bench prints `build: d1a5bfd4c (12284)`, a local commit that holds the patch.

The same build with the patch's new kernels switched off (`GGML_CUDA_PQ2R=0`, `GGML_CUDA_PATTN=0`), three repetitions. This is not the stock
release: an earlier four-row kernel for small batches stays on.

| model                          |       size |     params | backend    | ngl |  fa |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --: | --------------: | -------------------: |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) |   6.97 GiB |    27.32 B | CUDA       |  99 |   1 |           pp512 |        138.97 ± 0.51 |
| qwen35 27B PQ2_0 - 2.13 bpw (group 128) |   6.97 GiB |    27.32 B | CUDA       |  99 |   1 |           tg128 |         27.88 ± 0.02 |

PTQ1_0 and Q2_0 were not tested.

## Additional observations (server with MTP, not llama-bench)

`llama-server` on the same build, 60,000 tokens of context, q4_0 KV cache, `-ub 2048`, `draft-mtp` with n-max 2, one user, greedy:

| Test | t/s |
|---|---:|
| Decode, mean of 4 short prompts, up to 220 tokens each | 56-57 |
| Decode at about 42,800 tokens of context, easy text with all drafts accepted | 53.0 |
| Prefill, 1,000 new tokens | 198 |
| Prefill, 42,186 tokens in one go | 186 |

Decode with MTP depends on how many drafts are accepted: the four prompts ranged from 45 to 66 t/s. Output is not bit-identical to the unpatched
kernels. More measurements, method and limits: [Bonsai-2.5-27B-on-a-Tesla-P100](https://github.com/KorbenDallas501/Bonsai-2.5-27B-on-a-Tesla-P100).

The patch, measurements and this report were made with AI coding agents under human supervision.
