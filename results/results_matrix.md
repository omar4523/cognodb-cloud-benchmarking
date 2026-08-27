### 1. Data Ingestion Performance
| Database            | Instance Specs                                    |   Nodes / sec |   Edges / sec | Total Load Time (s)   |
|---------------------|---------------------------------------------------|---------------|---------------|-----------------------|
| CognoDB Cloud       | 0.5 vCPU (burstable), 256 MB RAM, 1 GB Storage    |        5429.5 |        9491.2 | 17.88s                |
| Kùzu DB             | 1 vCPU / 256 MB Buffer Pool, Disk-backed Columnar |       23563.7 |      370717   | 0.82s                 |
| DuckDB Graph        | 1 vCPU / 256 MB RAM limit, Columnar Vectorized    |       23306.5 |      316074   | 0.89s                 |
| In-Memory CSR Index | 1 vCPU / 256 MB RAM limit, Fast Graph Adjacency   |      221827   |      472598   | 0.37s                 |


### 2. Graph Traversal Latency (ms)
| Database            | 1-Hop (p50 / p95)   | 2-Hop (p50 / p95)   | 3-Hop (p50 / p95)   |
|---------------------|---------------------|---------------------|---------------------|
| CognoDB Cloud       | 141.18 / 145.49 ms  | 153.74 / 232.9 ms   | 157.32 / 185.39 ms  |
| Kùzu DB             | 2.77 / 3.14 ms      | 10.42 / 15.06 ms    | 22.89 / 115.71 ms   |
| DuckDB Graph        | 1.01 / 1.27 ms      | 6.91 / 12.26 ms     | 13.36 / 23.46 ms    |
| In-Memory CSR Index | 0.0 / 0.0 ms        | 0.05 / 0.19 ms      | 0.2 / 0.8 ms        |


### 3. Lookups & Aggregations Latency (ms)
| Database            | Point Lookup (p50/p95)   | Filtered Lookup (p50/p95)   | Group-By (p50/p95)   | Views Agg (p50/p95)   |
|---------------------|--------------------------|-----------------------------|----------------------|-----------------------|
| CognoDB Cloud       | 141.38 / 163.67 ms       | 151.55 / 157.74 ms          | 156.59 / 233.3 ms    | 155.69 / 168.07 ms    |
| Kùzu DB             | 1.74 / 2.15 ms           | 2.0 / 2.36 ms               | 1.81 / 2.03 ms       | 1.66 / 1.93 ms        |
| DuckDB Graph        | 0.84 / 1.32 ms           | 1.1 / 1.59 ms               | 2.28 / 2.93 ms       | 0.86 / 1.05 ms        |
| In-Memory CSR Index | 0.0 / 0.0 ms             | 1.1 / 1.31 ms               | 1.97 / 2.81 ms       | 1.26 / 1.65 ms        |


### 4. Mixed Concurrent Read/Write Workload (QPS & Latency)
| Database            | 1 Client QPS (p50)     | 10 Clients QPS (p50)   | 40 Clients QPS (p50)   |
|---------------------|------------------------|------------------------|------------------------|
| CognoDB Cloud       | 6.86 QPS (141.87 ms)   | 63.7 QPS (140.25 ms)   | 252.73 QPS (141.43 ms) |
| Kùzu DB             | 278.55 QPS (2.93 ms)   | 476.73 QPS (7.1 ms)    | 460.71 QPS (7.33 ms)   |
| DuckDB Graph        | 696.06 QPS (1.11 ms)   | 546.7 QPS (6.14 ms)    | 552.99 QPS (6.29 ms)   |
| In-Memory CSR Index | 366712.09 QPS (0.0 ms) | 143635.44 QPS (0.0 ms) | 143377.46 QPS (0.0 ms) |


### 5. Observable Resource Footprint
| Database            | Instance / Tier            | Configured Limit                                  | Memory Usage                      | Disk / Storage Usage            |
|---------------------|----------------------------|---------------------------------------------------|-----------------------------------|---------------------------------|
| CognoDB Cloud       | c0 (Free Tier)             | 0.5 vCPU (burstable), 256 MB RAM, 1 GB Storage    | Managed Cloud (256 MB c0 ceiling) | Managed Cloud (1 GB c0 ceiling) |
| Kùzu DB             | Embedded (Buffer Capped)   | 1 vCPU / 256 MB Buffer Pool, Disk-backed Columnar | Capped Buffer Pool: 256.0 MB      | 0.00 MB on disk                 |
| DuckDB Graph        | Embedded Columnar (Capped) | 1 vCPU / 256 MB RAM limit, Columnar Vectorized    | Capped RAM: 256MB                 | 0.51 MB on disk                 |
| In-Memory CSR Index | In-Memory CSR (Capped)     | 1 vCPU / 256 MB RAM limit, Fast Graph Adjacency   | RAM: ~0.56 MB (256MB Cap)         | 0.0 MB (Pure In-Memory)         |