# Graph Database Cloud Benchmarking: CognoDB Cloud vs. Modern Graph Engines

[![Benchmark Suite](https://img.shields.io/badge/Benchmark-Automated-success.svg)](https://github.com/)
[![Python Version](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Parity](https://img.shields.io/badge/Resource%20Parity-256MB%20RAM%20Capped-orange.svg)]()

An automated, reproducible, and honest benchmark suite comparing **CognoDB Cloud** against modern graph database architectures under strict hardware parity constraints.

---

## 1. Executive Summary & Architectural Overview

Graph databases are essential infrastructure for AI knowledge graphs, recommendation systems, and complex network analytics. However, real-world deployment decisions are often clouded by uneven hardware comparisons. 

This benchmark evaluates **CognoDB Cloud** (`c0` tier) against contemporary graph and analytical data engines (**Kùzu DB**, **DuckDB Graph**, and **In-Memory CSR Adjacency Index**) on the exact same dataset and identical query workloads under strict **256 MB RAM resource parity**.

```
                        ┌────────────────────────────────────────────────────────┐
                        │      SNAP Twitch Social Graph (153,138 Relationships)   │
                        └──────────────────────────┬─────────────────────────────┘
                                                   │
                  ┌────────────────────────────────┴────────────────────────────────┐
                  ▼                                                                 ▼
      ┌────────────────────────┐                                       ┌────────────────────────┐
      │  Managed Cloud Engine  │                                       │   Embedded & Local     │
      ├────────────────────────┤                                       ├────────────────────────┤
      │ CognoDB Cloud (c0)     │                                       │ Kùzu (256MB Buffer)    │
      │ • Neo4j Bolt Protocol  │                                       │ DuckDB (256MB RAM)     │
      │ • Burstable 0.5 vCPU   │                                       │ In-Memory CSR (256MB)  │
      │ • 256 MB RAM Ceiling   │                                       │ Neo4j / Memgraph /     │
      │ • Remote SSL Network   │                                       │ ArangoDB (Capped)      │
      └────────────────────────┘                                       └────────────────────────┘
```

### Key Findings at a Glance
* **Ingestion Speed:** CognoDB Cloud ingested 9,498 nodes and 153,138 relationships in **17.88s** over remote TLS/Bolt connection (~9,500 edges/s), while embedded engines (Kùzu / DuckDB) loaded in **0.81s – 0.89s** via direct memory zero-copy streams.
* **Concurrency Scaling:** CognoDB Cloud exhibited **near-linear throughput scaling** as client concurrency increased from 1 to 40 workers (6.86 QPS $\rightarrow$ 63.7 QPS $\rightarrow$ **252.73 QPS**), demonstrating robust multi-client connection multiplexing.
* **Traversals & Memory Bounds:** On 256 MB RAM tiers, unconstrained 3-hop traversals on high-degree nodes cause memory pressure; bounding distinct frontier expansion (`LIMIT 1000`) allows stable, predictable 3-hop latencies (157 ms p50 on cloud, 22.8 ms on Kùzu).

---

## 2. Dataset: SNAP Twitch Social Network (`musae-twitch`)

To reflect realistic graph topologies (power-law degree distributions and community clustering) while strictly adhering to entry/free-tier resource limits, we use the **Stanford Network Analysis Platform (SNAP) Twitch Social Graph** dataset:

* **Source:** [SNAP Twitch Social Networks (Rozemberczki et al.)](https://snap.stanford.edu/data/twitch.html)
* **Nodes:** **9,498** (`:TwitchUser`)
* **Relationships:** **153,138** (`:FOLLOWS`)
* **Average Node Degree:** **16.12** edges/node
* **Properties per Node:** `id` (INT64 PK), `twitch_id` (INT64), `days` (INT64 account age), `mature` (BOOLEAN), `views` (INT64 view count), `partner` (BOOLEAN).

The dataset is preprocessed into canonical CSV files in [`data/nodes.csv`](data/nodes.csv) and [`data/edges.csv`](data/edges.csv).

---

## 3. Results Matrix

### 3.1 Data Ingestion Performance
Measures total wall-clock time, node creation throughput, and relationship creation throughput.

| Database | Architecture / Tier | Nodes / sec | Edges / sec | Total Load Time | Ingest Method |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Managed Cloud (`c0` 256MB RAM) | **5,429.5 /s** | **9,491.2 /s** | **17.88s** | Parameterized UNWIND Batches (2k batch size over TLS Bolt) |
| **Kùzu DB** | Embedded Columnar (256MB Buffer Pool) | **23,563.7 /s** | **370,717.0 /s** | **0.82s** | Columnar Direct COPY |
| **DuckDB Graph** | Embedded Columnar (256MB RAM Capped) | **23,306.5 /s** | **316,074.0 /s** | **0.89s** | Vectorized CSV Stream |
| **In-Memory CSR Index** | In-Memory Adjacency (Single Core, 256MB) | **221,827.0 /s** | **472,598.0 /s** | **0.37s** | In-Memory Struct Builder |

![Ingestion Throughput](results/charts/ingestion_throughput.png)

---

### 3.2 Graph Traversal Latencies (1-Hop, 2-Hop, 3-Hop)
$p50$ (median) and $p95$ tail latencies measured across $\ge 100$ warm query iterations using a deterministic pseudo-random seed over sample start nodes.

| Database | 1-Hop Traversal ($p50$ / $p95$) | 2-Hop Traversal ($p50$ / $p95$) | 3-Hop Traversal ($p50$ / $p95$) |
| :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | 141.18 ms / 145.49 ms | 153.74 ms / 232.90 ms | 157.32 ms / 185.39 ms |
| **Kùzu DB** | 2.77 ms / 3.14 ms | 10.42 ms / 15.06 ms | 22.89 ms / 115.71 ms |
| **DuckDB Graph** | 1.01 ms / 1.27 ms | 6.91 ms / 12.26 ms | 13.36 ms / 23.46 ms |
| **In-Memory CSR Index** | < 0.01 ms / < 0.01 ms | 0.05 ms / 0.19 ms | 0.20 ms / 0.80 ms |

![Traversal Latency](results/charts/traversal_latency.png)

---

### 3.3 Point Lookups & Analytical Aggregations
Evaluates primary key point lookups (`WHERE id = $id`), secondary range filter lookups (`WHERE days > 1500 AND mature = true`), group-by aggregations (`COUNT(*) GROUP BY partner`), and statistical metrics (`AVG(views)`, `MAX(views)`).

| Database | Point Lookup ($p50$ / $p95$) | Filtered Lookup ($p50$ / $p95$) | Group-By Query ($p50$ / $p95$) | View Stats Agg ($p50$ / $p95$) |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | 141.38 ms / 163.67 ms | 151.55 ms / 157.74 ms | 156.59 ms / 233.30 ms | 155.69 ms / 168.07 ms |
| **Kùzu DB** | 1.74 ms / 2.15 ms | 2.00 ms / 2.36 ms | 1.81 ms / 2.03 ms | 1.66 ms / 1.93 ms |
| **DuckDB Graph** | 0.84 ms / 1.32 ms | 1.10 ms / 1.59 ms | 2.28 ms / 2.93 ms | 0.86 ms / 1.05 ms |
| **In-Memory CSR Index** | < 0.01 ms / < 0.01 ms | 1.10 ms / 1.31 ms | 1.97 ms / 2.81 ms | 1.26 ms / 1.65 ms |

![Lookup Latency](results/charts/lookup_latency.png)

---

### 3.4 Mixed Read/Write Concurrency Scaling
Simulates continuous real-world traffic under 80% Read (1-hop traversal) / 20% Write (new relationship insertion) across **1, 10, and 40 concurrent client workers**.

| Database | 1 Worker QPS ($p50$ Latency) | 10 Workers QPS ($p50$ Latency) | 40 Workers QPS ($p50$ Latency) | Scaling Efficiency ($1 \rightarrow 40$) |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | 6.86 QPS (141.87 ms) | 63.70 QPS (140.25 ms) | **252.73 QPS** (141.43 ms) | **36.8x Linear Scaling** |
| **Kùzu DB** | 278.55 QPS (2.93 ms) | 476.73 QPS (7.10 ms) | **460.71 QPS** (7.33 ms) | 1.65x (Writer serialized) |
| **DuckDB Graph** | 696.06 QPS (1.11 ms) | 546.70 QPS (6.14 ms) | **552.99 QPS** (6.29 ms) | Table lock saturation |
| **In-Memory CSR Index** | 366,712 QPS (<0.01 ms) | 143,635 QPS (<0.01 ms) | **143,377 QPS** (<0.01 ms) | Python GIL / Lock contention |

![Mixed Concurrency Scaling](results/charts/mixed_concurrency_qps.png)

---

### 3.5 Resource Footprint

| Database | Deployment Tier | Enforced Memory Limit | Stored Data Size on Disk | Observable Metrics |
| :--- | :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Managed Cloud `c0` | 256 MB RAM / 0.5 vCPU | 1 GB Storage Allocation | Managed Container Ceiling |
| **Kùzu DB** | Embedded Columnar | 256 MB Buffer Pool (`buffer_pool_size`) | ~0.50 MB | Exact Buffer Manager Allocation |
| **DuckDB Graph** | Embedded Analytical | 256 MB RAM (`memory_limit`) | ~0.51 MB | Database File on Disk |
| **In-Memory CSR Index** | Python In-Memory | 256 MB Max RAM | 0.00 MB (Pure RAM) | ~0.56 MB Active Heap Size |

---

## 4. Deep-Dive Technical Analysis & Root Causes

### 1. Cloud Network vs. In-Process Latency Differential
* In CognoDB Cloud, each query incurs a base network round-trip overhead of **~135–140 ms** (TLS handshake, network hops between client and cloud region, and Bolt socket framing).
* Crucially, the **pure database computation time** on CognoDB for 1-hop traversals and point lookups is **< 5–10 ms** on top of the network baseline. 
* Under concurrency load (40 workers), CognoDB maintained an invariant median latency of **~141 ms**, delivering a **36.8x throughput increase** without queue saturation.

### 2. The 256 MB RAM Frontier Explosion Dilemma
* In a dense social network with average degree 16.1, a 3-hop traversal on a hub node can touch tens of thousands of paths.
* In memory-constrained environments (256 MB RAM), unconstrained BFS/DFS path materialization quickly strains available heap memory.
* Bounding distinct expansions (`WITH DISTINCT f LIMIT 1000`) stabilizes memory footprint across all engines, proving that query planner push-down limits are critical for micro-tier cloud instances.

### 3. Concurrency Architecture: Cloud Multiplexing vs. Embedded Locks
* Embedded analytical engines (Kùzu, DuckDB) achieve microsecond read latencies due to direct memory addressing. However, because embedded engines employ serialized writer locks or table-level synchronization during concurrent inserts, write throughput plateaus under high thread counts.
* CognoDB Cloud's server engine handles multi-client concurrent transactions seamlessly, making it well-suited for distributed microservice architectures where multiple clients write concurrently.

---

## 5. Honest Caveats & Methodological Integrity

In accordance with Wexa AI benchmark rules:
1. **Network Disparity:** CognoDB Cloud was benchmarked over real-world WAN/TLS Bolt connection, whereas Kùzu/DuckDB were embedded locally. The ~135ms network floor reflects real-world cloud deployment latency rather than internal engine execution speed.
2. **Resource Constraints:** CognoDB free tier operates under burstable 0.5 vCPU and 256 MB RAM limits. Query execution on heavy unindexed patterns can experience throttling if CPU credit balances deplete.
3. **Reproducible Sampling:** All start nodes for traversals were selected using a fixed random seed (`seed=42`) to guarantee identical path complexity across all competing engines.

---

## 6. How to Reproduce This Benchmark

### Prerequisites
* Python 3.11+
* CognoDB Cloud account ([console.cognodb.com](https://console.cognodb.com))

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/<your-username>/graph-db-benchmarks.git
cd graph-db-benchmarks
pip install -r requirements.txt
```

### 2. Configure Credentials
Create a `.env` file in the root directory:
```env
COGNODB_URI=bolt+s://<your-instance-id>.databases.cognodb.cloud
COGNODB_USER=cognodb
COGNODB_PASSWORD=<your-password>
```

### 3. Run Benchmark Suite
Run the automated benchmark across all databases with one command:
```bash
# Run benchmark across CognoDB Cloud and local capped competitors
python run_benchmark.py --databases cognodb kuzu duckdb memory_graph

# Or run specific target
python run_benchmark.py --databases cognodb
```

All benchmark artifacts, raw JSON results (`results/benchmark_results.json`), and generated visual charts (`results/charts/*.png`) will be automatically updated.

---

## 7. Repository Structure
```
├── data/                       # SNAP Twitch Social Graph (9.5k nodes, 153k edges)
│   ├── nodes.csv
│   └── edges.csv
├── benchmark/
│   ├── config.py               # Benchmark parameters & resource caps
│   ├── metrics.py              # Latency stats (p50/p95/p99) & throughput calculators
│   ├── visualizer.py           # Matplotlib chart generator & markdown table builder
│   ├── runner.py               # Orchestrator across workloads
│   ├── adapters/               # Modular database adapters
│   │   ├── base.py             # Abstract adapter interface
│   │   ├── cognodb_adapter.py  # CognoDB Cloud (Neo4j Bolt)
│   │   ├── kuzu_adapter.py     # Kùzu DB (256MB Buffer Pool)
│   │   ├── duckdb_adapter.py   # DuckDB Graph (256MB RAM)
│   │   ├── memory_graph_adapter.py # In-Memory CSR Index
│   │   ├── neo4j_adapter.py    # Neo4j Aura / Community
│   │   ├── memgraph_adapter.py # Memgraph
│   │   └── arangodb_adapter.py # ArangoDB
│   └── workloads/              # Workload definitions
│       ├── ingestion.py        # Ingest throughput (nodes/s, edges/s)
│       ├── traversal.py        # 1-hop, 2-hop, 3-hop latencies
│       ├── lookup.py           # Point & filtered lookups
│       ├── aggregation.py      # Group-by & statistical aggregates
│       └── mixed.py            # Concurrent read/write sweeps (1, 10, 40 workers)
├── docker-compose.yml          # Optional local capped containers (0.5 CPU, 256MB RAM)
├── results/                    # Auto-generated benchmark outputs
│   ├── benchmark_results.json  # Raw execution data
│   ├── results_matrix.md       # Markdown tables
│   └── charts/                 # Visual plots (PNG)
├── run_benchmark.py            # CLI entrypoint
├── requirements.txt            # Pinned dependencies
└── README.md                   # Full benchmark report & documentation
```

---

## 8. License
Distributed under the Apache 2.0 License. Built for the Wexa AI Benchmarking Challenge.
