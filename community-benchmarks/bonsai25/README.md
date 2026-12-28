# Bonsai 2.5 Community Benchmarks

Benchmarks for [Ternary-Bonsai-2.5-27B](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF). Keep each packing, backend and runtime profile separate. MTP bundle filenames do not imply speculative decoding was enabled.

## Results — native pp512/tg128

| Format | Hardware | Backend | PP512 (t/s) | TG128 (t/s) | Details |
|---|---|---|---:|---:|---|
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 979.88 | 46.33 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL XMX (released commit) (Linux, prism-b12220) | 980.18 | 46.33 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 755.29 | 38.28 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp SYCL baseline (Linux, prism-b12220) | 756.59 | 38.27 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0-mtp` (plain inference) | NVIDIA Tesla P100 16 GB | llama.cpp CUDA 12.9 (Windows, cefef7c + community Pascal patch) | 225.77 | 36.94 | [link](cuda-tesla-p100-16gb-windows.md) |
| `PTQ1_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 279.67 | 28.03 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PQ2_0-mtp` (plain inference) | Intel Arc Pro B50 16 GB | llama.cpp SYCL (Windows, prism-b10787) | 727.29 | 24.22 | [link](sycl-arc-pro-b50-16gb-windows.md) |
| `PQ2_0` | Intel Arc B580 12 GB | llama.cpp Vulkan baseline (Linux, prism-b12220) | 369.86 | 12.50 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | NVIDIA RTX 2050 4 GB | llama.cpp CUDA + CPU, ngl42 (Windows, prism-b12232) | 165.02 | 5.29 | [link](cuda-rtx2050-4gb-windows.md) |
| `PTQ1_0` (MTP bundle, plain inference) | NVIDIA RTX 2050 4 GB | llama.cpp CUDA + CPU, ngl42 (Windows, prism-b12232) | 162.65 | 4.87 | [link](cuda-rtx2050-4gb-windows.md) |
| `PQ2_0` | Intel Core i7-8700 (6 threads) | llama.cpp CPU (6 threads) (Linux, prism-b12220) | 2.73 | 3.20 | [link](sycl-vulkan-cpu-arc-b580-i7-8700-linux.md) |
| `PTQ1_0` | NVIDIA RTX 2050 4 GB | llama.cpp CUDA ngl99, oversubscribed (Windows, prism-b12232) | 25.11 | 1.87 | [link](cuda-rtx2050-4gb-windows.md) |

## Other existing submissions

- [RTX 2050 4 GB, Windows](cuda-rtx2050-4gb-windows.md): partial/offload configurations and memory constraints; its existing pp512/tg128 rows are indexed above with the original settings and build distinguished.

## How to submit

Use the [llama.cpp family template](../bonsai2/TEMPLATE-llama-cpp.md), adapted to Bonsai 2.5 model filenames, and name the report `<backend>-<hardware>-<os>.md` (lowercase and dashes). Plain `./setup.sh` currently selects Bonsai 2.5; pin the runtime release, model filename and revision/hash for reproducibility. Include hardware/OS/driver/backend versions, all command overrides, means/variation and raw output. Note skipped/unsupported measurements. Add matching native pp512/tg128 rows here and in the [main index](../README.md#bonsai-25-27b). Keep serving, MTP, context, quality, vision, energy and loading experiments in separate labeled sections. Do not put unmatched lengths or partial/offload estimates into the native summary columns.
