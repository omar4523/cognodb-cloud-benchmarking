import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

# Dataset Paths
DATA_DIR = ROOT_DIR / "data"
NODES_CSV = DATA_DIR / "nodes.csv"
EDGES_CSV = DATA_DIR / "edges.csv"

# Benchmark Configuration
BENCHMARK_CONFIG = {
    "random_seed": 42,
    "warmup_iterations": 10,
    "query_iterations": 100,  # >= 100 iterations per section 5.2
    "sample_node_count": 50,  # distinct start nodes for traversals
    "mixed_workload_duration_sec": 6,  # duration for each concurrency level
    "concurrency_levels": [1, 10, 40],   # concurrency sweeps per section 7
    "mixed_read_ratio": 0.8,            # 80% read / 20% write
    "batch_size": 2000,                 # Ingestion batch size
}

# Database Configurations (All strictly capped at 256MB RAM / 0.5-1 vCPU for fairness)
# All credentials and URIs are loaded from environment variables (.env)
DB_CONFIGS = {
    "cognodb": {
        "name": "CognoDB Cloud",
        "type": "cloud",
        "uri": os.getenv("COGNODB_URI", ""),
        "user": os.getenv("COGNODB_USER", "cognodb"),
        "password": os.getenv("COGNODB_PASSWORD", ""),
        "tier": "c0 (Free Tier)",
        "specs": "0.5 vCPU (burstable), 256 MB RAM, 1 GB Storage",
    },
    "kuzu": {
        "name": "Kùzu DB",
        "type": "embedded",
        "db_path": str(ROOT_DIR / "kuzu_benchmark_db"),
        "buffer_pool_size": 256 * 1024 * 1024,  # Exactly 256 MB RAM buffer cap for parity
        "max_num_threads": 1,                   # 0.5 - 1 core cap for parity
        "tier": "Embedded Columnar (Capped)",
        "specs": "1 vCPU / 256 MB Buffer Pool, Disk-backed Columnar",
    },
    "duckdb": {
        "name": "DuckDB Graph",
        "type": "embedded",
        "db_path": str(ROOT_DIR / "duckdb_benchmark.db"),
        "memory_limit": "256MB",                # 256MB RAM cap
        "threads": 1,
        "tier": "Embedded Analytical SQL (Capped)",
        "specs": "1 vCPU / 256 MB RAM limit, Columnar Vectorized",
    },
    "memory_graph": {
        "name": "In-Memory CSR Index",
        "type": "in-memory",
        "tier": "In-Memory Adjacency (Capped)",
        "specs": "1 vCPU / 256 MB RAM limit, Fast Graph Adjacency",
    },
    "neo4j": {
        "name": "Neo4j Aura / Community",
        "type": "cloud/local",
        "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        "user": os.getenv("NEO4J_USER", "neo4j"),
        "password": os.getenv("NEO4J_PASSWORD", ""),
        "tier": "AuraDB Free / Capped",
        "specs": "0.5 - 1 vCPU, 512 MB RAM, Native Cypher",
    },
    "memgraph": {
        "name": "Memgraph",
        "type": "local/cloud",
        "uri": os.getenv("MEMGRAPH_URI", "bolt://localhost:7688"),
        "user": os.getenv("MEMGRAPH_USER", ""),
        "password": os.getenv("MEMGRAPH_PASSWORD", ""),
        "tier": "Docker (Capped)",
        "specs": "0.5 vCPU, 256 MB RAM, In-Memory C++ Engine",
    },
    "arangodb": {
        "name": "ArangoDB",
        "type": "local/cloud",
        "url": os.getenv("ARANGODB_URL", "http://localhost:8529"),
        "user": os.getenv("ARANGODB_USER", "root"),
        "password": os.getenv("ARANGODB_PASSWORD", ""),
        "db_name": "benchmark_db",
        "tier": "Docker (Capped)",
        "specs": "0.5 vCPU, 256 MB RAM, Multi-Model (AQL)",
    }
}
