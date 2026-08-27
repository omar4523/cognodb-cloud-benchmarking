import time
import random
from typing import Dict, Any, List
from benchmark.adapters.base import BaseGraphAdapter
from benchmark.metrics import LatencyStats

def run_traversal_workload(
    adapter: BaseGraphAdapter,
    sample_nodes: List[int],
    warmup_iters: int = 20,
    query_iters: int = 100
) -> Dict[str, Any]:
    print(f"[{adapter.name}] Running traversal workload (Warmup: {warmup_iters}, Iterations: {query_iters})...")

    results = {}

    for hop, func_name in [(1, "traversal_1hop"), (2, "traversal_2hop"), (3, "traversal_3hop")]:
        traversal_func = getattr(adapter, func_name)
        
        # 1. Warm-up phase
        for _ in range(warmup_iters):
            start_node = random.choice(sample_nodes)
            try:
                traversal_func(start_node)
            except Exception:
                pass

        # 2. Measurement phase
        latencies = []
        cold_latencies = []
        
        for i in range(query_iters):
            start_node = sample_nodes[i % len(sample_nodes)]
            t0 = time.perf_counter()
            try:
                traversal_func(start_node)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies.append(elapsed_ms)
            except Exception as e:
                print(f"Error during {hop}-hop traversal query: {e}")

        stats = LatencyStats.calculate(latencies)
        results[f"{hop}_hop"] = stats

    return results
