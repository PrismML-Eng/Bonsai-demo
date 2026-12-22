# Bonsai 2 Community Benchmarks

Benchmark results submitted by the community running
[Bonsai 2 27B](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf) on their own hardware.

## Results

### Bonsai-2-27B

| Band | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|------|----------|---------|------------:|------------:|---------|
| `PQ2_0` | NVIDIA RTX 5090 32 GB | llama.cpp CUDA 12.8 (Linux) | 4,075 | 143.0 | [link](cuda-rtx5090-linux.md) |
| `PTQ1_0` | NVIDIA RTX 5090 32 GB | llama.cpp CUDA 12.8 (Linux) | 4,117 | 133.0 | [link](cuda-rtx5090-linux.md) |
| `PTQ1_0` | NVIDIA RTX 5070 Ti 16 GB | llama.cpp CUDA 13.3 (Windows) | 1,959 | 99.3 | [link](cuda-rtx5070ti-16gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 5080 16 GB | llama.cpp CUDA 13.3 (Windows) | 2,345 | 92.5 | [link](cuda-rtx5080-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 5080 16 GB | llama.cpp CUDA 13.3 (Windows) | 1,017 | 89.3 | [link](cuda-rtx5080-16gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 5070 Ti 16 GB | llama.cpp CUDA 13.3 (Windows) | 2,045 | 86.9 | [link](cuda-rtx5070ti-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 4090 24 GB | llama.cpp CUDA (Windows) | 1,597 | 86.0 | [link](cuda-rtx4090-windows.md) |
| `PQ2_0` | NVIDIA RTX 4090 24 GB | llama.cpp CUDA (Windows) | 3,285 | 84.9 | [link](cuda-rtx4090-windows.md) |
| `PQ2_0` | NVIDIA RTX 3090 Ti 24 GB | llama.cpp CUDA (Linux) | 1,552 | 81.6 | [link](cuda-rtx3090ti-linux.md) |
| `PTQ1_0` | NVIDIA RTX 3090 Ti 24 GB | llama.cpp CUDA (Linux) | 805 | 67.7 | [link](cuda-rtx3090ti-linux.md) |
| `PTQ1_0` | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 562.2 | 51.25 | [link](cuda-titanv-12gb-linux.md) |
| `PTQ1_0` | NVIDIA RTX A4000 16 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 769.9 | 49.49 | [link](cuda-rtxa4000-16gb-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 968.27 | 49.20 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` (community MTP file, plain inference) | NVIDIA RTX 5070 Ti Laptop 12 GB | llama.cpp CUDA (Windows) | 1,135 | 49.0 | [link](cuda-rtx5070ti-laptop-windows.md) |
| `PTQ1_0` | NVIDIA RTX 5070 Ti Laptop 12 GB | llama.cpp CUDA (Windows) | 527 | 49.0 | [link](cuda-rtx5070ti-laptop-windows.md) |
| `PQ2_0` (MTP bundle, plain inference) | AMD Radeon RX 9070 XT 16 GB | llama.cpp ROCm/HIP (Proxmox) | 1,258 | 48.64 | [link](rocm-hip-rx9070xt-proxmox.md) |
| `PQ2_0` | AMD Radeon RX 9070 XT 16 GB | llama.cpp ROCm/HIP (Proxmox) | 1,259 | 48.53 | [link](rocm-hip-rx9070xt-proxmox.md) |
| `PTQ1_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 466.28 | 48.10 | [link](cuda-rtx2060super-8gb-windows.md) |
| `PQ2_0` | AMD Radeon RX 7800 XT 16 GB | llama.cpp ROCm/HIP | 316.3 | 46.8 | [link](rocm-hip-rx7800xt-fedora44.md) |
| `PQ2_0` | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 528.2 | 46.66 | [link](cuda-titanv-12gb-linux.md) |
| `PQ2_0` | NVIDIA Tesla V100-SXM2 16 GB | llama.cpp CUDA (Windows) | 798 | 46.0 | [link](cuda-tesla-v100-windows.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork Torchit1 arc-b580-v0.10.1) | 1,560 | 45.89 | [link](sycl-arc-b580-12gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork Torchit1 arc-b580-v0.10.1) | 1,533 | 45.87 | [link](sycl-arc-b580-12gb-windows.md) |
| `PTQ1_0` (community mtp-lean graft, plain inference) | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork Torchit1 arc-b580-v0.10.1) | 1,562 | 45.45 | [link](sycl-arc-b580-12gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 3070 8 GB | llama.cpp CUDA 12.8 (Linux) | 612 | 45.0 | [link](cuda-rtx3070-laptop-8gb-linux.md) |
| `PQ2_0` | AMD Radeon RX 6800 XT 16 GB | llama.cpp ROCm/HIP (Windows) | 266.4 | 44.9 | [link](rocm-hip-rx6800xt-windows.md) |
| `PQ2_0` | NVIDIA RTX 3070 8 GB | llama.cpp CUDA (Windows) | 838.9 | 43.7 | [link](cuda-rtx3070-8gb-windows.md) |
| `PQ2_0` | NVIDIA RTX A4000 16 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 758.2 | 42.42 | [link](cuda-rtxa4000-16gb-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 754.02 | 40.24 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork prism-b10777) | 380 | 34.84 | [link](vulkan-arc-b580-12gb-windows.md) |
| `PTQ1_0` | NVIDIA Tesla V100-SXM2 16 GB | llama.cpp CUDA (Windows) | 852 | 34.3 | [link](cuda-tesla-v100-windows.md) |
| `PTQ1_0` (community mtp-lean graft, plain inference, q4_0 KV) | AMD Radeon RX 7600 XT 16 GB | llama.cpp Vulkan (Windows, custom build on community fork Torchit1 v0.10.1) | 329.9 | 33.61 | [link](vulkan-rx7600xt-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 4070 Laptop 8 GB | llama.cpp CUDA (Windows) | 435.60 | 32.44 | [link](cuda-rtx4070-laptop-windows.md) |
| `Q2_0` (development) | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork prism-b10777) | 568 | 31.59 | [link](vulkan-arc-b580-12gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork prism-b10777) | 559 | 28.59 | [link](vulkan-arc-b580-12gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 477.00 | 28.52 | [link](cuda-rtx2060super-8gb-windows.md) |
| `Q2_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 466.75 | 28.31 | [link](cuda-rtx2060super-8gb-windows.md) |
| `2-bit` | Apple M3 Max 48 GB | MLX (mlx 0.32.2, mlx-vlm 0.6.17) | 165.9 | 27.1 | [link](mlx-m3-max-48gb-macos.md) |
| `PQ2_0` | Apple M3 Max 36 GB | llama.cpp Metal | 162.2 | 24.3 | [link](metal-m3-max-36gb-macos.md) |
| `PQ2_0` | AMD Strix Halo (Ryzen AI Max+ 395, Radeon 8060S) 128 GB UMA | llama.cpp Vulkan (Linux, prism-b12128) | 336.2 | 24.28 | [link](vulkan-strix-halo-8060s-linux.md) |
| `PQ2_0` | AMD BC-250 16 GB UMA | llama.cpp Vulkan (Linux, local patches) | 142.58 | 24.11 | [link](vulkan-bc250-linux.md) |
| `PQ2_0` | Tesla P40 24 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 254.4 | 23.16 | [link](cuda-teslap40-24gb-linux.md) |
| `PTQ1_0` | Apple M3 Max 36 GB | llama.cpp Metal | 136.8 | 21.9 | [link](metal-m3-max-36gb-macos.md) |
| `PQ2_0` | Apple M4 Pro 64 GB | llama.cpp Metal | 126.9 | 20.5 | [link](metal-m4-pro-64gb-macos.md) |
| `PTQ1_0` | Tesla P40 24 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 139.9 | 19.86 | [link](cuda-teslap40-24gb-linux.md) |
| `2-bit` | Apple M4 Pro 64 GB | MLX (mlx_lm 0.31.3) | 97.9 | 18.9 | [link](metal-m4-pro-64gb-macos.md) |
| `PTQ1_0` | Apple M4 Pro 64 GB | llama.cpp Metal | 98.6 | 17.3 | [link](metal-m4-pro-64gb-macos.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 364.37 | 12.51 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `Q2_0` (development) | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork Torchit1 arc-b580-v0.10.1) | 770 | 10.26 | [link](sycl-arc-b580-12gb-windows.md) |
| `PQ2_0` | Apple M5 (Air) 16 GB | llama.cpp Metal (fork b10777) | 88.8 | 7.82 | [link](metal-m5-air-16gb-macos.md) |
| `PQ2_0` | AMD Radeon RX 580 8 GB | llama.cpp Vulkan (Linux) | 36.67 | 7.26 | [link](vulkan-amd-radeon-rx-580-linux.md) |
| `PTQ1_0` | Apple M5 (Air) 16 GB | llama.cpp Metal (fork b10777) | 79.7 | 7.03 | [link](metal-m5-air-16gb-macos.md) |
| `PTQ1_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 58.70 | 6.53 | [link](vulkan-arc-140t-windows.md) |
| `PTQ1_0` | AMD Radeon RX 580 8 GB | llama.cpp Vulkan (Linux) | 49.03 | 5.50 | [link](vulkan-amd-radeon-rx-580-linux.md) |
| `PQ2_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 118.86 | 5.11 | [link](vulkan-arc-140t-windows.md) |
| `Q2_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 121.94 | 4.29 | [link](vulkan-arc-140t-windows.md) |

## Additional Bonsai 2 sizes on Intel Arc B580 / Core i7-8700

| Family | Size | Format | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|---|---|---|---|---|---|---|---|
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 81.61 | 38.08 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 6865.08 | 199.61 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 7574.70 | 206.38 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 3199.09 | 102.77 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 25.12 | 16.88 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 2929.15 | 122.43 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 3245.11 | 139.48 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 1369.12 | 58.70 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 10.92 | 10.15 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 2214.07 | 91.68 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 2701.50 | 107.51 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 1117.19 | 38.10 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |

## How to Submit

1. Run `BONSAI_FAMILY=bonsai2 ./setup.sh` on macOS/Linux or `.\setup.ps1` in Windows PowerShell.
   Select Bonsai 2 explicitly (the default is now Bonsai 2.5); setup downloads `PQ2_0` and the required fork binaries.
   For `PTQ1_0`, download it from the model repository above and pass its path to
   `llama-bench -m` (`BONSAI_MODEL` selects a size, not a file path).
   The [Q2_0 file](https://huggingface.co/prism-ml/Ternary-Bonsai-2-27B-gguf/blob/main/Ternary-Bonsai-2-27B-Q2_0.gguf) is also welcome for benchmarking via `-m`.
   It uses the official llama.cpp `Q2_0` format and runs on our fork or on upstream
   llama.cpp [b11556](https://github.com/ggml-org/llama.cpp/releases/tag/b11556) or newer.
2. Copy [TEMPLATE-llama-cpp.md](TEMPLATE-llama-cpp.md) to
   `<backend>-<hardware>-<os>.md` here (lowercase, dashes). Keep tested formats in
   the same machine report, with separate commands and raw results for each.
3. Include the exact model filename, binary release or commit, hardware, OS,
   driver/backend version, and benchmark command. `PQ2_0`, `PTQ1_0`, and development `Q2_0` results are welcome;
   one is enough if that is what you tested. Note any skipped or unsupported runs.
4. Add a row per tested packing to the table above and the
   [Bonsai 2 table in the main index](../README.md#bonsai-2-27b), then open a PR.

Use pp512/tg128 for the summary tables. Preserve raw output (including variation)
in the report. Keep different builds or settings labeled separately.

MLX submissions are also welcome in this folder. Identify the model, runtime versions,
harness, and prompt/generation lengths. Only put matching pp512/tg128 measurements
in those columns. Keep server, long-context, speculative decoding, and vision or
quality checks in separate labeled sections, with their commands and workloads.

## End-to-end serving reports

- [M4 Max 64GB, macOS: Bonsai 2 PQ2_0 Metal, MLX 2-bit and Ollama NVFP4/MLX](metal-mlx-m4-max-64gb-macos.md)
  — Korean extraction, synthetic vision and mock tool calls, with final results and setup notes. PP512/TG128 not measured; cache/speculation settings differ.

- [M3 24GB, macOS: Speculative Decoding with DFlash2 Drafters](metal-m3-10c-24gb-dflash-macos.md) — 8.65 t/s baseline boosted to 11.05 to 13.00 t/s (+22% to +41%), output SHA-256 digests matched the baseline in the tested greedy runs.
