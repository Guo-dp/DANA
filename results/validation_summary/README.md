# DANA supplementary experiment results

These experiments evaluate query-adaptive routing, rank-based index deployment, static search baselines, and snapshot maintenance. Recall refers to Recall@10. The results below use the stated workload, index configuration, and measurement protocol.

## Query-adaptive routing

On SIFT1M with four synthetic attributes, 1% nominal joint selectivity, and a rotating narrow attribute, all graphs used DSG construction parameters `M=10, efConstruction=48, efMax=96`. At search `ef=512`, each fixed graph reached 83.64–84.89% recall and performed 4,976–5,010 distance evaluations per query. Four-graph MinSpan reached 99.18% recall with 1,752 evaluations. All methods applied the full conjunction when admitting results. The four-graph configuration used additional memory.

Across SIFT1M and DEEP-1M at 1% and 5% selectivity, the median fixed-graph adaptive-ef to MinSpan distance-count ratios were 3.91× for rotation (5/8 conditions jointly met the recall target), 2.82× for long-tail workloads (6/8), and 2.98× for paired overlap (5/8). With equal spans, MinSpan used the same fixed graph and the ratio was approximately 1.00× (8/8).

## Budgeted deployment before graph construction

The eight-attribute experiment used `M=12, efConstruction=64, efMax=160`. Storage per attribute was approximately 2.43 GiB including the graph, reordered vectors, and rank-to-record mapping. Span-Greedy used historical query rank widths to select the deployed attributes.

| Budget | Span-Greedy attributes | Full-score attributes | Span-Greedy cumulative build time | Full-score cumulative build time | Span-Greedy ready time | Full-score ready time |
|---|---|---|---:|---:|---:|---:|
| 2 graphs | BD | BD | 1,940 s | 8,779 s | 996 s | 1,187 s |
| 4 graphs | BDFH | BCDE | 4,760 s | 8,779 s | 1,494 s | 1,191 s |

Cumulative build time sums candidate build times. Ready time measures elapsed time to a queryable deployment under the tested schedule. In the 40-condition workload-transfer replay with a frozen search budget, Span-Greedy and full scoring each met the recall target in 24 conditions. The frequency baseline met it in 30. The replay combines the effects of deployment and search-budget mismatch after workload shifts.

## Static throughput retest

SIFT1M and DEEP-1M used 1%, 5%, and 10% selectivity, two workload types based on whether new predicates were contained in historical predicates, 8 and 16 GiB peak-process-memory caps, and 95% and 99% recall targets. Each operating point used the same 200 held-out queries across five randomized, same-core rounds per dataset on a shared server. Each ratio is the median across operating points of the median paired-round throughput ratio. Comparisons require both methods to meet the target in validation and all five test rounds and fit the stated cap.

| Baseline | Jointly feasible conditions | Conditions with higher DANA throughput | Median DANA / baseline throughput |
|---|---:|---:|---:|
| SIEVE adapter | 48 / 48 | 48 | 13.32× |
| Filtered HNSW | 46 / 48 | 38 | 1.69× |
| Multi-iRangeGraph adapter | 34 / 48 | 34 | 3.15× |

The caps were shared ceilings. Observed peak memory was 2.23–14.84 GiB for DANA, 0.71–1.05 GiB for SIEVE, 0.63–0.75 GiB for HNSW, and 6.17–9.22 GiB for Multi-iRangeGraph. The SIEVE adapter included construction and release of uncached query bitmaps in query timing. Multi-iRangeGraph used independent attribute graphs and MinSpan. Throughput ratios depend on these configurations and the timing protocol.

In a separate static SIFT100K experiment with eight attributes and 1,000 queries, single-attribute search followed by the remaining filters reached 99.23% recall for DIGRA with 1,024 candidates and 99.54% for RangePQ with 2,048 candidates and exact reranking. The two adapters were evaluated for feasibility without memory-matched tuning.

## App-Reviews diagnostics

On 300 held-out queries, the timestamp graph achieved 94.47% recall at `ef=1024`, compared with 92.13% for both the Span-Greedy pair and all three graphs. Exact fallback for short returns lifted the timestamp result to 95.27%. Queries that already returned ten results accounted for 142 of 166 missing neighbors. At `ef=8192` without fallback, the timestamp graph reached 98.57% and three graphs reached 96.03%. On the same queries the earlier SIEVE adapter reached 99.47% and exact scanning reached 100%.

## SIFT1M snapshot audit

After 50,000 sequential attribute updates, the same 1,000 queries were checked against exact truth for the updated state. Initial AC graphs used `(M, efConstruction, efMax) = (16, 100, 400)` and rebuilt graphs used `(12, 64, 160)`.

| Stage | Recall | QPS | P95 latency |
|---|---:|---:|---:|
| Before snapshot switch | 99.47% | 197 | 6.34 ms |
| After switch | 98.52% | 735 | 1.94 ms |
| After reload | 98.52% | 944 | 1.27 ms |
| After 100 deletions | 98.48% | 908 | 1.50 ms |

All 1,000 result lists matched between switch and reload. The audit observed no invalid, stale, duplicate, or deleted IDs. Query timing excludes rebuild time. Construction parameters differed between the two snapshots, so the recall difference cannot be attributed to rebuilding alone. The audit covered a single sequential rebuild and reload.
