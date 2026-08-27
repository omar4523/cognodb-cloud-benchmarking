import time
import random
from typing import Dict, Any, List
from benchmark.adapters.base import BaseGraphAdapter
from benchmark.metrics import LatencyStats

def run_lookup_workload(
    adapter: BaseGraphAdapter,
    sample_nodes: List[int],
    warmup_iters: int = 20,
    query_iters: int = 100
) -> Dict[str, Any]:
    print(f"[{adapter.name}] Running lookup workload (Point & Filtered)...")

    # --- Point Lookup ---
    # Warm-up
    for _ in range(warmup_iters):
        adapter.point_lookup(random.choice(sample_nodes))

    point_latencies = []
    for i in range(query_iters):
        node_id = sample_nodes[i % len(sample_nodes)]
        t0 = time.perf_counter()
        adapter.point_lookup(node_id)
        point_latencies.append((time.perf_counter() - t0) * 1000.0)

    # --- Filtered Lookup ---
    # Warm-up
    for _ in range(warmup_iters):
        adapter.filtered_lookup(min_days=1500)

    filtered_latencies = []
    days_thresholds = [500, 1000, 1500, 2000, 2500]
    for i in range(query_iters):
        min_days = days_thresholds[i % len(days_thresholds)]
        t0 = time.perf_counter()
        adapter.filtered_lookup(min_days=min_days)
        filtered_latencies.append((time.perf_counter() - t0) * 1000.0)

    return {
        "point_lookup": LatencyStats.calculate(point_latencies),
        "filtered_lookup": LatencyStats.calculate(filtered_latencies),
        "indexed_properties": ["id", "days"]
    }
