# Intel Arc B580 / Core i7-8700 public benchmark evidence

All nine models are **Ternary** Bonsai language models. Binary 1-bit Bonsai and Bonsai Image are outside this contribution.

- `native-pp512-tg128.json`: 37 complete native runs, 74 emitted result rows, 370 timed samples; exact commands/environments and native nanosecond/token-rate arrays. Only binary/model path prefixes are normalized.
- `models.json`, `projectors.json`, `configuration.json`: exact scientific model/software/hardware identities, public model revisions, SHA256 values and pinned release assets/build settings.
- `observations.md`: separately labeled serving/MTP, context, quality, vision/OCR, GPU-board energy and SAS/NVMe loading results and commands.
- `quality/`, `context-trials.json`, `vision-trials.json`, `loading-trials.json`: sanitized per-trial evidence. `summary.json` contains the corresponding aggregate values. Fixtures, expected outputs and manual judgments are included; narrative name redactions are explicit.
- `storage-metrics.json`: all 60 separate storage loads and their mean/SD groups. Block read counters include background I/O; warm RAM-cache service is not a disk bandwidth score.
- `source-manifest.json`: hashes/sizes of 4,654 original referenced raw artifacts, not the entire retained raw tree. `publication-sha256.json` binds the exact public package. Sanitized projections do not hash to their original raw bytes.

Run from any directory:

```bash
python3 community-benchmarks/data/arc-b580-i7-8700-linux/validate_public.py
```

The validator checks all native statistics, commands, family tables/index coverage, all storage group statistics, file hashes, links, table shape, and independently recomputes all secondary aggregates through `verify.py`. It uses only the Python standard library, starts no model, and makes no network requests. The coding checker executes only AST-restricted generated functions in a bounded subprocess against the fixed 13 functional cases. Manual judgments remain subjective evidence. Included images are synthetic fixtures, not customer documents.

Five deterministic repetitions measure repeatability rather than independent semantic examples. Interrupted/unrun measurements remain unmeasured. No production-readiness, concurrent-residency, concurrent-throughput or distributed-deployment qualification is claimed.
