import json
import random
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd

from benchmark.config import (
    NODES_CSV,
    EDGES_CSV,
    BENCHMARK_CONFIG,
    DB_CONFIGS,
    ROOT_DIR
)
from benchmark.adapters import get_adapter
from benchmark.metrics import BenchmarkResult
from benchmark.workloads import (
    run_ingestion_workload,
    run_traversal_workload,
    run_lookup_workload,
    run_aggregation_workload,
    run_mixed_workload
)
from benchmark.visualizer import generate_charts, format_markdown_tables

class BenchmarkRunner:
    def __init__(self, target_dbs: List[str] = None):
        self.target_dbs = target_dbs or list(DB_CONFIGS.keys())
        self.results: Dict[str, Dict[str, Any]] = {}
        
        # Load dataset
        print(f"Loading dataset from {NODES_CSV} and {EDGES_CSV}...")
        self.nodes_df = pd.read_csv(NODES_CSV)
        self.edges_df = pd.read_csv(EDGES_CSV)
        print(f"Loaded {len(self.nodes_df):,} nodes and {len(self.edges_df):,} edges.")

        # Fixed random seed for sample start nodes
        random.seed(BENCHMARK_CONFIG["random_seed"])
        all_ids = self.nodes_df["id"].tolist()
        self.sample_nodes = random.sample(all_ids, min(BENCHMARK_CONFIG["sample_node_count"], len(all_ids)))

    def run_single_db(self, db_id: str) -> BenchmarkResult:
        if db_id not in DB_CONFIGS:
            raise ValueError(f"Database '{db_id}' not found in configuration.")

        config = DB_CONFIGS[db_id]
        print(f"\n=======================================================")
        print(f" Starting Benchmark: {config['name']} ({config['specs']})")
        print(f"=======================================================\n")

        result = BenchmarkResult(db_id=db_id, db_name=config["name"], specs=config["specs"])
        adapter = get_adapter(db_id, config)

        try:
            print(f"Connecting to {config['name']}...")
            adapter.connect()
            print("Connected successfully.")

            # 1. Ingestion
            print("\n--- Workload 1: Data Ingestion ---")
            result.ingestion = run_ingestion_workload(
                adapter,
                self.nodes_df,
                self.edges_df,
                batch_size=BENCHMARK_CONFIG["batch_size"]
            )

            # 2. Traversals
            print("\n--- Workload 2: Graph Traversals (1-Hop, 2-Hop, 3-Hop) ---")
            result.traversals = run_traversal_workload(
                adapter,
                self.sample_nodes,
                warmup_iters=BENCHMARK_CONFIG["warmup_iterations"],
                query_iters=BENCHMARK_CONFIG["query_iterations"]
            )

            # 3. Lookups
            print("\n--- Workload 3: Point & Filtered Lookups ---")
            result.lookups = run_lookup_workload(
                adapter,
                self.sample_nodes,
                warmup_iters=BENCHMARK_CONFIG["warmup_iterations"],
                query_iters=BENCHMARK_CONFIG["query_iterations"]
            )

            # 4. Aggregations
            print("\n--- Workload 4: Aggregations & Group-By ---")
            result.aggregations = run_aggregation_workload(
                adapter,
                warmup_iters=BENCHMARK_CONFIG["warmup_iterations"],
                query_iters=BENCHMARK_CONFIG["query_iterations"]
            )

            # 5. Mixed Workload
            print("\n--- Workload 5: Mixed Read/Write Concurrency Sweeps ---")
            result.mixed = run_mixed_workload(
                adapter,
                sample_nodes=self.sample_nodes,
                total_nodes=len(self.nodes_df),
                concurrency_levels=BENCHMARK_CONFIG["concurrency_levels"],
                read_ratio=BENCHMARK_CONFIG["mixed_read_ratio"],
                duration_per_level=BENCHMARK_CONFIG["mixed_workload_duration_sec"]
            )

            # 6. Footprint
            result.footprint = adapter.get_footprint()

        except Exception as e:
            print(f"[ERROR] Exception during benchmark for {config['name']}: {e}")
            result.errors.append(str(e))
        finally:
            try:
                adapter.close()
            except Exception:
                pass

        return result

    def run_all(self) -> Dict[str, Any]:
        for db_id in self.target_dbs:
            res = self.run_single_db(db_id)
            self.results[db_id] = res.to_dict()

        # Save results
        results_dir = ROOT_DIR / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        
        json_path = results_dir / "benchmark_results.json"
        with open(json_path, "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n[OK] Raw results saved to: {json_path}")

        # Generate charts
        charts_dir = results_dir / "charts"
        generate_charts(self.results, charts_dir)
        print(f"[OK] Visual charts generated in: {charts_dir}")

        # Generate markdown tables
        md_tables = format_markdown_tables(self.results)
        md_path = results_dir / "results_matrix.md"
        with open(md_path, "w") as f:
            f.write(md_tables)
        print(f"[OK] Markdown matrix saved to: {md_path}")

        print("\n" + md_tables)
        return self.results
