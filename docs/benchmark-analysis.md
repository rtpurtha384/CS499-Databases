# Benchmark analysis

[Return to README](../README.md)

## Method

The historical JSON files record MongoDB 9.0.4, 10,000 documents, four workloads, one warm-up and ten timed retrievals per workload and mode. Timings use `perf_counter` around cursor creation and materialization. MongoDB `explain` with `executionStats` separately reports documents and keys examined and execution stages. Paginated queries sort by `_id` and limit to ten records. Baseline indexes: `_id_`; indexed condition adds `idx_rescue_criteria`.

## First-page comparison

| Workload | Before (ms) | After (ms) | Reduction | Documents before | Documents after |
|---|---:|---:|---:|---:|---:|
| Unfiltered Dataset | 0.427 | 0.271 | 36.53% | 10 | 10 |
| Water Rescue | 12.866 | 0.407 | 96.84% | 4,222 | 17 |
| Mountain/Wilderness Rescue | 30.984 | 0.494 | 98.41% | 10,000 | 5 |
| Disaster Rescue/Tracking | 23.466 | 0.379 | 98.38% | 10,000 | 4 |

## Complete workload and mode comparison

| Workload | Mode | Before mean (ms) | After mean (ms) | Documents before | Documents after | Records returned |
|---|---|---:|---:|---:|---:|---:|
| Unfiltered Dataset | unbounded | 35.117 | 31.830 | 10,000 | 10,000 | 10,000 |
| Unfiltered Dataset | paginated | 0.427 | 0.271 | 10 | 10 | 10 |
| Water Rescue | unbounded | 5.599 | 0.349 | 10,000 | 17 | 17 |
| Water Rescue | paginated | 12.866 | 0.407 | 4,222 | 17 | 10 |
| Mountain/Wilderness Rescue | unbounded | 9.106 | 0.270 | 10,000 | 5 | 5 |
| Mountain/Wilderness Rescue | paginated | 30.984 | 0.494 | 10,000 | 5 | 5 |
| Disaster Rescue/Tracking | unbounded | 12.949 | 0.374 | 10,000 | 4 | 4 |
| Disaster Rescue/Tracking | paginated | 23.466 | 0.379 | 10,000 | 4 | 4 |

Pagination alone reduced unfiltered transfer volume in record counts, but initially increased filtered retrieval time. Mountain/wilderness retrieval rose from 9.106 ms unbounded to 30.984 ms paginated before indexing, then fell to 0.494 ms after indexing. The compound index addresses the selective query workload rather than merely limiting returned records.

## Interpretation and limitations

Percentages use rounded recorded means. Unfiltered first-page documents examined remain ten; its timing difference cannot be attributed directly to the rescue index. Indexed filtered queries still require sorting. Measurements include driver retrieval and materialization, not complete dashboard response time, concurrent load, or production latency. Cache and system conditions may affect results. No write overhead or index storage benchmark was performed.

## Evidence and optional reproduction

- [Baseline JSON](../baseline_benchmark_results.json)
- [Indexed JSON](../indexed_benchmark_results.json)
- [Baseline script](../benchmark_database.py)
- [Indexed script](../benchmark_indexed_database.py)

Use a disposable local server at the scripts' literal localhost:27017 endpoint with the original dataset and only the identifier index for the baseline. Run the baseline script, configure the rescue index, then run the indexed script. Both scripts write their respective JSON files; run in a disposable working copy to preserve historical evidence. Do not remove indexes from an existing application database. No new benchmark run is required for this portfolio.
