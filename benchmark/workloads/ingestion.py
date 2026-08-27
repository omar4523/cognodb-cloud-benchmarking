import time
import pandas as pd
from typing import Dict, Any
from benchmark.adapters.base import BaseGraphAdapter

def run_ingestion_workload(adapter: BaseGraphAdapter, nodes_df: pd.DataFrame, edges_df: pd.DataFrame, batch_size: int = 2000) -> Dict[str, Any]:
    print(f"[{adapter.name}] Clearing database and resetting schema...")
    adapter.clear_database()
    
    print(f"[{adapter.name}] Creating indexes...")
    adapter.create_indexes()

    num_nodes = len(nodes_df)
    num_edges = len(edges_df)

    print(f"[{adapter.name}] Ingesting {num_nodes:,} nodes...")
    t_nodes_start = time.perf_counter()
    nodes_time = adapter.load_nodes(nodes_df, batch_size=batch_size)
    
    print(f"[{adapter.name}] Ingesting {num_edges:,} edges...")
    t_edges_start = time.perf_counter()
    edges_time = adapter.load_edges(edges_df, batch_size=batch_size)

    total_time = nodes_time + edges_time
    nodes_per_sec = num_nodes / nodes_time if nodes_time > 0 else 0
    edges_per_sec = num_edges / edges_time if edges_time > 0 else 0

    return {
        "nodes_count": num_nodes,
        "edges_count": num_edges,
        "nodes_load_time_sec": round(nodes_time, 2),
        "edges_load_time_sec": round(edges_time, 2),
        "total_wall_clock_time_sec": round(total_time, 2),
        "nodes_per_sec": round(nodes_per_sec, 2),
        "edges_per_sec": round(edges_per_sec, 2)
    }
