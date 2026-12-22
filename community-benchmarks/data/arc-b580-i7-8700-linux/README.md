# Intel Arc B580 / Core i7-8700 extended benchmark evidence

Follow-up to [native benchmark PR #306](https://github.com/PrismML-Eng/Bonsai-demo/pull/306), separated at the maintainer's request. This contribution is results and supporting evidence only. It contains no executable validation or model-code harness.

- [Extended observations](observations.md): serving/MTP, context, quality, vision/OCR, GPU-board energy and SAS/NVMe loading, each with its own workload and limitations.
- `quality/`, `quality-fixtures.json`, `manual-review.json`: 1,095 responses from complete five-repeat profiles, plus 13 earlier partial-profile responses excluded from the comparison. Manual judgments remain subjective.
- `context-trials.json`, `vision-trials.json`, `loading-trials.json`: 290 context trials, 95 vision responses and 90 original cold/warm loads. Synthetic image fixtures and expected values are included.
- `storage-metrics.json`: 60 separate storage loads and their mean/SD groups. RAM-cache service is not disk bandwidth.
- `summary.json`: the original aggregate projection. Native throughput lives in the separate family reports and three native JSON files from #306; this follow-up does not change those results or indexes.
- `source-manifest.json`: original hashes/sizes for 4,654 referenced raw artifacts, including artifacts not shipped here. It identifies original source bytes, not the sanitized projections. `publication-sha256.json` separately binds the files available in this public package (excluding itself).

Every restored evidence payload is byte-identical to the original submission at [`f148f8d92bf55f64308fd995136b080edeedbe7a`](https://github.com/sandtiger812/Bonsai-demo/tree/f148f8d92bf55f64308fd995136b080edeedbe7a/community-benchmarks/data/arc-b580-i7-8700-linux), except this README, the observations introduction and the regenerated public-file manifest. The complete original, including historical tools, remains on `community/intel-arc-b580-complete-evidence`; those tools are excluded from this contribution. No benchmark was rerun.

Narrative-name redactions explicitly distinguish original output/judgment hashes from published-text hashes. Machine-scored classification/JSON/tool/coding answers are unchanged. Five deterministic repetitions measure repeatability, not independent semantic examples. No CPU-quality, concurrency, distributed-deployment or production-readiness qualification is claimed.
