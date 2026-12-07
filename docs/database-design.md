# Database design

[Return to README](../README.md)

## Architecture and responsibilities

Original: Dash notebook → reusable CRUD module → MongoDB → complete matching records → client-side table operations and visualizations.

Enhanced: Dash notebook → validated `AnimalShelter` methods → MongoDB filtering, sorting, pagination and aggregation → bounded table page and separate breed summary → dashboard.

The original rescue filters and map remain available. Additional filters are composed with the rescue criteria rather than replacing them. The table and breed chart use the same effective filter; the chart is not limited to the current table page.

## Data access

`read_paginated` validates page and page size, counts matches, applies deterministic sorting, skips the requested offset and limits returned records. Defaults are page 1 and 10 records; maximum page size is 100 and maximum offset is 100,000. Up to three requested sort fields are validated, with `_id` used as a tie-breaker when needed. The response includes total records, total pages and navigation metadata.

`get_breed_distribution` uses `$match`, `$group`, `$sort` and `$project` to summarize the full matching population. The unfiltered dataset contains 817 breed groups; this is a reduction in result items compared with 10,000 individual records, not a measured bandwidth reduction.

## Index design

`configure_indexes.py` creates `idx_rescue_criteria` in ascending field order: `animal_type`, `sex_upon_outcome`, `breed`, `age_upon_outcome_in_weeks`. The index targets the equality, membership and range predicates of the rescue workloads. The existing `_id_` index is preserved. Filtered indexed plans still include a sort for first-page `_id` ordering.

## Trade-offs

| Decision | Benefit | Limitation |
|---|---|---|
| Offset pagination | Bounded table retrieval | Deep offsets become expensive; cursor pagination is a future option |
| Compound index | Fewer examined documents for rescue queries | Storage and write maintenance overhead |
| Deterministic ordering | Stable ordering for unchanged data | Not a snapshot across concurrent writes |
| Separate count and aggregation | Accurate full-filter summaries under stable data | Separate operations may observe different database states |
| Dashboard aggregation cache | Avoids redundant aggregation | External changes with unchanged counts can leave cached summaries stale |
| Legacy data preservation | Retains original outcomes | Existing anomalies remain; new writes use stricter rules |

See [benchmark analysis](benchmark-analysis.md) and [security design](security-and-data-integrity.md).
