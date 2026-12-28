# Community Benchmarks

Benchmark results submitted by the community, organized by model. **We are especially looking for Bonsai 2 27B numbers right now**: any hardware, any backend, five minutes with `llama-bench`. See [How to Submit](#how-to-submit).

## Bonsai 2.5 27B

Released-commit results unless the row says otherwise; MTP is disabled in all native throughput rows. B580 SYCL packings converge to shared GPU layouts; Vulkan uses different packing-specific kernel paths. See the [confirmed source paths and performance hypotheses](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md#packing-performance-confirmed-source-paths-and-remaining-hypotheses) for the near-equal SYCL speeds and the 27B Vulkan PQ2_0 decode gap. These are workload/build-specific observations.

| Format | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|---|---|---|---:|---:|---|
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 979.88 | 46.33 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 980.18 | 46.33 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 755.29 | 38.28 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 756.59 | 38.27 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0-mtp` (plain inference) | NVIDIA Tesla P100 16 GB | llama.cpp CUDA 12.9 (Windows, cefef7c + community Pascal patch) | 225.77 | 36.94 | [link](bonsai25/cuda-tesla-p100-16gb-windows.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 279.67 | 28.03 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0-mtp` (plain inference) | Intel Arc Pro B50 16 GB | llama.cpp SYCL (Windows, prism-b10787) | 727.29 | 24.22 | [link](bonsai25/sycl-arc-pro-b50-16gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 369.86 | 12.50 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | NVIDIA RTX 2050 4 GB | llama.cpp CUDA + CPU, ngl42 (Windows, prism-b12232) | 165.02 | 5.29 | [link](bonsai25/cuda-rtx2050-4gb-windows.md) |
| `PTQ1_0` (MTP bundle, plain inference) | NVIDIA RTX 2050 4 GB | llama.cpp CUDA + CPU, ngl42 (Windows, prism-b12232) | 162.65 | 4.87 | [link](bonsai25/cuda-rtx2050-4gb-windows.md) |
| `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 2.73 | 3.20 | [link](bonsai25/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | NVIDIA RTX 2050 4 GB | llama.cpp CUDA ngl99, oversubscribed (Windows, prism-b12232) | 25.11 | 1.87 | [link](bonsai25/cuda-rtx2050-4gb-windows.md) |

## Bonsai 2 27B

The previous generation (`bonsai2`; select `BONSAI_FAMILY=bonsai2`). Results are sorted by TG128;
keep each packing on its own row. These are community measurements on the stated
hardware and build, not controlled comparisons across machines. See the linked reports
for commands, raw output, memory use, and configuration.

| Format | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|--------|----------|---------|------------:|------------:|---------|
| `PQ2_0` | NVIDIA RTX 5090 32 GB | llama.cpp CUDA 12.8 (Linux) | 4,075 | 143.0 | [link](bonsai2/cuda-rtx5090-linux.md) |
| `PTQ1_0` | NVIDIA RTX 5090 32 GB | llama.cpp CUDA 12.8 (Linux) | 4,117 | 133.0 | [link](bonsai2/cuda-rtx5090-linux.md) |
| `PTQ1_0` | NVIDIA RTX 5070 Ti 16 GB | llama.cpp CUDA 13.3 (Windows) | 1,959 | 99.3 | [link](bonsai2/cuda-rtx5070ti-16gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 5080 16 GB | llama.cpp CUDA 13.3 (Windows) | 2,345 | 92.5 | [link](bonsai2/cuda-rtx5080-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 5080 16 GB | llama.cpp CUDA 13.3 (Windows) | 1,017 | 89.3 | [link](bonsai2/cuda-rtx5080-16gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 5070 Ti 16 GB | llama.cpp CUDA 13.3 (Windows) | 2,045 | 86.9 | [link](bonsai2/cuda-rtx5070ti-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 4090 24 GB | llama.cpp CUDA (Windows) | 1,597 | 86.0 | [link](bonsai2/cuda-rtx4090-windows.md) |
| `PQ2_0` | NVIDIA RTX 4090 24 GB | llama.cpp CUDA (Windows) | 3,285 | 84.9 | [link](bonsai2/cuda-rtx4090-windows.md) |
| `PQ2_0` | NVIDIA RTX 3090 Ti 24 GB | llama.cpp CUDA (Linux) | 1,552 | 81.6 | [link](bonsai2/cuda-rtx3090ti-linux.md) |
| `PTQ1_0` | NVIDIA RTX 3090 Ti 24 GB | llama.cpp CUDA (Linux) | 805 | 67.7 | [link](bonsai2/cuda-rtx3090ti-linux.md) |
| `PTQ1_0` | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 562.2 | 51.25 | [link](bonsai2/cuda-titanv-12gb-linux.md) |
| `PTQ1_0` | NVIDIA RTX A4000 16 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 769.9 | 49.49 | [link](bonsai2/cuda-rtxa4000-16gb-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 968.27 | 49.20 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` (MTP bundle, plain inference) | AMD Radeon RX 9070 XT 16 GB | llama.cpp ROCm/HIP (Proxmox) | 1,258 | 48.64 | [link](bonsai2/rocm-hip-rx9070xt-proxmox.md) |
| `PQ2_0` | AMD Radeon RX 9070 XT 16 GB | llama.cpp ROCm/HIP (Proxmox) | 1,259 | 48.53 | [link](bonsai2/rocm-hip-rx9070xt-proxmox.md) |
| `PTQ1_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 466.28 | 48.10 | [link](bonsai2/cuda-rtx2060super-8gb-windows.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL, oneAPI 2026.1 (Linux) | 1,593 | 47.9 | [link](bonsai2/sycl-arc-b580-linux.md) |
| `PQ2_0` | AMD Radeon RX 7800 XT 16 GB | llama.cpp ROCm/HIP | 316.3 | 46.8 | [link](bonsai2/rocm-hip-rx7800xt-fedora44.md) |
| `PQ2_0` | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 528.2 | 46.66 | [link](bonsai2/cuda-titanv-12gb-linux.md) |
| `PQ2_0` | NVIDIA Tesla V100-SXM2 16 GB | llama.cpp CUDA (Windows) | 798 | 46.0 | [link](bonsai2/cuda-tesla-v100-windows.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork) | 1,560 | 45.89 | [link](bonsai2/sycl-arc-b580-12gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork) | 1,533 | 45.87 | [link](bonsai2/sycl-arc-b580-12gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 3070 8 GB | llama.cpp CUDA 12.8 (Linux) | 612 | 45.0 | [link](bonsai2/cuda-rtx3070-laptop-8gb-linux.md) |
| `PQ2_0` | AMD Radeon RX 6800 XT 16 GB | llama.cpp ROCm/HIP (Windows) | 266.4 | 44.9 | [link](bonsai2/rocm-hip-rx6800xt-windows.md) |
| `PQ2_0` | NVIDIA RTX 3070 8 GB | llama.cpp CUDA (Windows) | 838.9 | 43.7 | [link](bonsai2/cuda-rtx3070-8gb-windows.md) |
| `PQ2_0` | NVIDIA RTX A4000 16 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 758.2 | 42.42 | [link](bonsai2/cuda-rtxa4000-16gb-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 754.02 | 40.24 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork) | 380 | 34.84 | [link](bonsai2/vulkan-arc-b580-12gb-windows.md) |
| `PTQ1_0` | NVIDIA Tesla V100-SXM2 16 GB | llama.cpp CUDA (Windows) | 852 | 34.3 | [link](bonsai2/cuda-tesla-v100-windows.md) |
| `PTQ1_0` (community mtp-lean graft, plain inference, q4_0 KV) | AMD Radeon RX 7600 XT 16 GB | llama.cpp Vulkan (Windows, custom build on community fork Torchit1 v0.10.1) | 329.9 | 33.61 | [link](bonsai2/vulkan-rx7600xt-16gb-windows.md) |
| `PTQ1_0` | NVIDIA RTX 4070 Laptop 8 GB | llama.cpp CUDA (Windows) | 435.60 | 32.44 | [link](bonsai2/cuda-rtx4070-laptop-windows.md) |
| `Q2_0` (development) | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork) | 568 | 31.59 | [link](bonsai2/vulkan-arc-b580-12gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan (Windows, PrismML fork) | 559 | 28.59 | [link](bonsai2/vulkan-arc-b580-12gb-windows.md) |
| `PQ2_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 477.00 | 28.52 | [link](bonsai2/cuda-rtx2060super-8gb-windows.md) |
| `Q2_0` | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 466.75 | 28.31 | [link](bonsai2/cuda-rtx2060super-8gb-windows.md) |
| `2-bit` | Apple M3 Max 48 GB | MLX (mlx 0.32.2, mlx-vlm 0.6.17) | 165.9 | 27.1 | [link](bonsai2/mlx-m3-max-48gb-macos.md) |
| `PQ2_0` | Apple M3 Max 36 GB | llama.cpp Metal | 162.2 | 24.3 | [link](bonsai2/metal-m3-max-36gb-macos.md) |
| `PQ2_0` | AMD Strix Halo (Ryzen AI Max+ 395, Radeon 8060S) 128 GB UMA | llama.cpp Vulkan (Linux, prism-b12128) | 336.2 | 24.28 | [link](bonsai2/vulkan-strix-halo-8060s-linux.md) |
| `PQ2_0` | AMD BC-250 16 GB UMA | llama.cpp Vulkan (Linux, local patches) | 142.58 | 24.11 | [link](bonsai2/vulkan-bc250-linux.md) |
| `PQ2_0` | Tesla P40 24 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 254.4 | 23.16 | [link](bonsai2/cuda-teslap40-24gb-linux.md) |
| `PTQ1_0` | Apple M3 Max 36 GB | llama.cpp Metal | 136.8 | 21.9 | [link](bonsai2/metal-m3-max-36gb-macos.md) |
| `PTQ1_0` | Tesla P40 24 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 139.9 | 19.86 | [link](bonsai2/cuda-teslap40-24gb-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 364.37 | 12.51 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `Q2_0` (development) | Intel Arc B580 12 GB | llama.cpp SYCL (Windows, community fork) | 770 | 10.26 | [link](bonsai2/sycl-arc-b580-12gb-windows.md) |
| `PQ2_0` | Apple M5 (Air) 16 GB | llama.cpp Metal (fork b10777) | 88.8 | 7.82 | [link](bonsai2/metal-m5-air-16gb-macos.md) |
| `PQ2_0` | AMD Radeon RX 580 8 GB | llama.cpp Vulkan (Linux) | 36.67 | 7.26 | [link](bonsai2/vulkan-amd-radeon-rx-580-linux.md) |
| `PTQ1_0` | Apple M5 (Air) 16 GB | llama.cpp Metal (fork b10777) | 79.7 | 7.03 | [link](bonsai2/metal-m5-air-16gb-macos.md) |
| `PTQ1_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 58.70 | 6.53 | [link](bonsai2/vulkan-arc-140t-windows.md) |
| `PTQ1_0` | AMD Radeon RX 580 8 GB | llama.cpp Vulkan (Linux) | 49.03 | 5.50 | [link](bonsai2/vulkan-amd-radeon-rx-580-linux.md) |
| `PQ2_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 118.86 | 5.11 | [link](bonsai2/vulkan-arc-140t-windows.md) |
| `Q2_0` | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 121.94 | 4.29 | [link](bonsai2/vulkan-arc-140t-windows.md) |

## Earlier 27B families

Bonsai (1-bit, `Q1_0`) and Ternary-Bonsai (previous generation) results are sorted by
TG128. Ternary rows use `PQ2_0` unless noted; see the
[ternary format guide](ternary-bonsai/README.md#available-formats) for `PQ2_0` and
upstream-format `Q2_0` group-64 submissions.

The optional DSpark column records speculative decoding with a paired drafter.
Plain `llama-bench` does not exercise it. Server and standalone harness results are
not directly comparable; each report should identify its harness and workload.

| Family | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | DSpark TG (t/s) | Details |
|--------|----------|---------|------------:|------------:|----------------:|---------|
| Ternary | NVIDIA RTX PRO 6000 Blackwell 96 GB | llama.cpp CUDA | 4,552 | 129.9 | | [link](ternary-bonsai/cuda-rtx-pro-6000-blackwell-linux.md) |
| Bonsai (1-bit) | NVIDIA L40S 48 GB | llama.cpp CUDA | 2,937 | 107.5 | ~169 (1.60x) | [link](bonsai/cuda-l40s-27b-linux.md) |
| Bonsai (1-bit) | NVIDIA RTX 3090 24 GB | llama.cpp CUDA | 1,480 | 89.2 | | [link](bonsai/cuda-rtx3090-linux.md) |
| Ternary | NVIDIA RTX 3090 24 GB | llama.cpp CUDA | 1,478 | 80.5 | | [link](ternary-bonsai/cuda-rtx3090-linux.md) |
| Ternary | NVIDIA L40S 48 GB | llama.cpp CUDA | 3,036 | 74.3 | ~150 (2.06x, 2.4x math) | [link](ternary-bonsai/cuda-l40s-linux.md) |
| Ternary | NVIDIA RTX 4070 Ti SUPER 16 GB | llama.cpp CUDA (Windows) | 1,717 | 69.6 | | [link](ternary-bonsai/cuda-rtx4070tisuper-windows.md) |
| Bonsai (1-bit) | Apple M5 Max 48 GB | llama.cpp Metal | 796 | 63.9 | slower on this HW | [link](bonsai/metal-m5-max-48gb-macos.md) |
| Bonsai (1-bit) | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 552.4 | 56.47 | | [link](bonsai/cuda-titanv-12gb-linux.md) |
| Ternary | NVIDIA TITAN V 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 576.6 | 49.20 | | [link](ternary-bonsai/cuda-titanv-12gb-linux.md) |
| Ternary | NVIDIA RTX A5000 24 GB | llama.cpp CUDA | 1,036 | 48.2 | | [link](ternary-bonsai/cuda-rtxa5000-ubuntu.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 802.48 | 47.53 |  | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary | Apple M5 Max 48 GB | llama.cpp Metal | 816 | 45.8 | ~1.2x code/math only | [link](ternary-bonsai/metal-m5-max-48gb-macos.md) |
| Bonsai (1-bit) | NVIDIA DGX Spark (GB10) | llama.cpp CUDA | 1,024 | 45.4 | ~96.1 (2.21x, code) | [link](bonsai/cuda-gb10-27b-linux.md) |
| Ternary | NVIDIA RTX 5060 Ti 16 GB | llama.cpp CUDA | 1,029 | 44.4 | ~79 (1.78x) | [link](ternary-bonsai/cuda-rtx5060ti-linux.md) |
| Bonsai (1-bit) | NVIDIA RTX 2060 SUPER 8 GB | llama.cpp CUDA 12.4 (Windows, fork b12128) | 496.92 | 40.85 | | [link](bonsai/cuda-rtx2060super-8gb-windows.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 787.12 | 39.99 |  | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Bonsai (1-bit) | NVIDIA GeForce RTX 2060 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 431.2 | 29.96 | | [link](bonsai/cuda-rtx2060-12gb-linux.md) |
| Ternary | Apple M5 Pro 64 GB | MLX 2-bit | 466 | 29.5 | 34-49 (community dspark-mlx) | [link](ternary-bonsai/mlx-m5-pro-macos.md) |
| Ternary | NVIDIA DGX Spark (GB10) | llama.cpp CUDA | 1,005 | 29.2 | ~70.0 (2.45x, code) | [link](ternary-bonsai/cuda-gb10-27b-linux.md) |
| Bonsai (1-bit) | NVIDIA GeForce GTX 1080 Ti 11 GB | llama.cpp CUDA | 285 | 28.3 | | [link](bonsai/cuda-gtx1080ti-linux.md) |
| Ternary (Bonsai 2) | NVIDIA DGX Spark (GB10) | llama.cpp CUDA | 919 | 27.8 | ~57 (experimental, 1.9x blended, 2.5x math, 2.2x code) | [link](ternary-bonsai/cuda-gb10-bonsai2-27b-linux.md) |
| Ternary | Apple M5 Pro 64 GB | llama.cpp Metal | 130 | 26.5 | | [link](ternary-bonsai/mlx-m5-pro-macos.md) |
| Ternary | NVIDIA GeForce RTX 2060 12 GB | llama.cpp CUDA 12.4 (Linux, fork b10777) | 415.8 | 25.71 | | [link](ternary-bonsai/cuda-rtx2060-12gb-linux.md) |
| Ternary | Apple M4 Pro 64 GB | MLX 2-bit | 120 | 24.8 | | [link](ternary-bonsai/mlx-m4-pro-64gb-macos.md) |
| Ternary | NVIDIA GeForce GTX 1080 Ti 11 GB | llama.cpp CUDA | 278 | 20.5 | | [link](ternary-bonsai/cuda-gtx1080ti-linux.md) |
| Ternary | Apple M4 Pro 64 GB | llama.cpp Metal | 116 | 19.0 | slower on this HW | [link](ternary-bonsai/metal-m4-pro-64gb-macos.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 402.23 | 13.72 |  | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary | Apple M4 24 GB | MLX 2-bit | 65.2 | 12.7 | | [link](ternary-bonsai/mlx-m4-24gb-macos.md) |
| Ternary | Apple M3 Pro 18 GB | llama.cpp Metal | 78.6 | 12.6 | | [link](ternary-bonsai/metal-m3-pro-macos.md) |
| Bonsai (1-bit) | Apple M5 (Air) 16 GB | llama.cpp Metal (upstream b11630) | 84.2 | 11.54 | | [link](bonsai/metal-m5-air-16gb-macos.md) |
| Bonsai (1-bit) | Intel Arc 140T iGPU | llama.cpp Vulkan (Windows, fork b12128) | 119.26 | 7.45 | | [link](bonsai/vulkan-arc-140t-windows.md) |
| Ternary | Apple M5 (Air) 16 GB | llama.cpp Metal (upstream b11630, `Q2_g64`) | 80.2 | 6.68 | | [link](ternary-bonsai/metal-m5-air-16gb-macos.md) |
| Ternary | Apple M5 (Air) 16 GB | llama.cpp Metal (fork b9596, legacy `Q2_0`) | 34.1 | 6.06 | | [link](ternary-bonsai/metal-m5-air-16gb-macos.md) |

## 8B and smaller

| Family | Hardware | Backend | 8B PP512 (t/s) | 8B TG128 (t/s) | Details |
|--------|----------|---------|---------------:|---------------:|---------|
| Bonsai (1-bit) | NVIDIA RTX 3090 24 GB | llama.cpp CUDA | 5,593 | 263.3 | [link](bonsai/cuda-rtx3090-linux.md) |
| Ternary | NVIDIA RTX 3090 24 GB | llama.cpp CUDA | 5,380 | 230.3 | [link](ternary-bonsai/cuda-rtx3090-linux.md) |
| Ternary | NVIDIA RTX 4070 Ti SUPER 16 GB | llama.cpp CUDA (Windows) | 6,675 | 215.7 | [link](ternary-bonsai/cuda-rtx4070tisuper-windows.md) |
| Bonsai (1-bit) | NVIDIA GeForce RTX 3080 10 GB | llama.cpp CUDA | 4,770 | 197 | [link](bonsai/cuda-rtx3080-linux.md) |
| Bonsai (1-bit) | NVIDIA DGX Spark (GB10) | llama.cpp CUDA | 3,978 | 159 | [link](bonsai/cuda-gb10-linux.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 1220.31 | 128.60 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Bonsai (1-bit) | Apple M4 Pro 48 GB | llama.cpp Metal | 487 | 117 | [link](bonsai/metal-m4-pro-48gb-macos.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 1110.33 | 107.96 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Bonsai (1-bit) | NVIDIA GeForce GTX 1080 Ti 11 GB | llama.cpp CUDA | 1,008 | 101.2 | [link](bonsai/cuda-gtx1080ti-linux.md) |
| Bonsai (1-bit) | AMD Strix Halo 128 GB | llama.cpp ROCm HIP | 1,325 | 96 | [link](bonsai/rocm-hip-strix-halo-128gb-archlinux.md) |
| Ternary | NVIDIA GeForce GTX 1080 Ti 11 GB | llama.cpp CUDA | 985 | 68.8 | [link](ternary-bonsai/cuda-gtx1080ti-linux.md) |
| Bonsai (1-bit) | AMD Strix Halo 128 GB | llama.cpp Vulkan | 831 | 64 | [link](bonsai/vulkan-strix-halo-128gb-archlinux.md) |
| Bonsai (1-bit) | NVIDIA RTX A2000 Laptop (4 GB) | llama.cpp CUDA | 1,387 | 63 | [link](bonsai/cuda-rtxa2000-debian.md) |
| Ternary | Apple M3 Pro 18 GB | llama.cpp Metal | 288 | 51.3 | [link](ternary-bonsai/metal-m3-pro-macos.md) |
| Ternary | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 701.95 | 40.10 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 10.49 | 11.75 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |

## Additional Ternary Bonsai sizes

Five-repeat pp512/tg128 means from one machine; variation, commands and raw samples are in the linked family reports.

| Family | Size | Format | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|---|---|---|---|---|---|---|---|
| Ternary Bonsai 1 | 1.7B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 71.70 | 33.70 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 1.7B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 2593.05 | 208.54 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 1.7B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 2686.03 | 226.22 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 1.7B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 1592.86 | 110.39 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 4B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 21.05 | 19.90 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 1237.51 | 150.92 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 1285.91 | 167.44 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 1 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 787.77 | 61.78 | [link](ternary-bonsai/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 81.61 | 38.08 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 6865.08 | 199.61 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 7574.70 | 206.38 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 2B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 3199.09 | 102.77 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 25.12 | 16.88 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 2929.15 | 122.43 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 3245.11 | 139.48 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 4B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 1369.12 | 58.70 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 10.92 | 10.15 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 2214.07 | 91.68 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 2701.50 | 107.51 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| Ternary Bonsai 2 | 9B | `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 1117.19 | 38.10 | [link](bonsai2/sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |

## Model Families

- **[Bonsai 2.5](bonsai25/)**: the current default family (27B), with GGUF `PQ2_0`/`PTQ1_0` and optional built-in MTP.
- **[Bonsai 2](bonsai2/)**: the previous generation (2B, 4B, 9B, 27B) in GGUF (`PTQ1_0` and `PQ2_0`) and MLX 2-bit. The GGUF formats require this demo's llama.cpp fork; MLX uses the model's Hadamard-aware runtime.
- **[Bonsai (1-bit)](bonsai/)**: the 1-bit Bonsai family (27B, 8B, 4B, 1.7B) in GGUF and MLX 1-bit formats.
- **[Ternary-Bonsai](ternary-bonsai/)**: the ternary Bonsai family (27B, 8B, 4B, 1.7B) in GGUF (`PQ2_0` and `Q2_0` group-64) and MLX (2-bit) formats.

Each subfolder has its own README with results, submission templates, and filename conventions.

## How to Submit

For a serving workload comparison without PP512/TG128 measurements, see the
[M4 Max 64GB Bonsai 2 Metal/MLX report](bonsai2/metal-mlx-m4-max-64gb-macos.md).
These end-to-end, vision and mock-tool results are separate from the throughput tables.

1. Run `./setup.sh` on macOS/Linux or `.\setup.ps1` in Windows PowerShell to download models and binaries (the default family is Bonsai 2.5; `BONSAI_FAMILY=bonsai2` selects Bonsai 2; `BONSAI_FAMILY=ternary` or `BONSAI_FAMILY=bonsai` for the older families)
2. Go into the subfolder for your model family and follow its `README.md`:
   - [bonsai25/README.md](bonsai25/README.md)
   - [bonsai2/README.md](bonsai2/README.md)
   - [bonsai/README.md](bonsai/README.md)
   - [ternary-bonsai/README.md](ternary-bonsai/README.md)
3. Open a PR to this repo with your filled-in file placed inside the appropriate subfolder.
