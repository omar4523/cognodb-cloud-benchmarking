import time
from typing import Dict, Any
from benchmark.adapters.base import BaseGraphAdapter
from benchmark.metrics import LatencyStats

def run_aggregation_workload(
    adapter: BaseGraphAdapter,
    warmup_iters: int = 20,
    query_iters: int = 100
) -> Dict[str, Any]:
    print(f"[{adapter.name}] Running aggregation workload (Group-By & Statistical Aggregates)...")

    # 1. Group By (COUNT(*) GROUP BY partner)
    for _ in range(warmup_iters):
        adapter.aggregation_groupby()

    groupby_latencies = []
    for _ in range(query_iters):
        t0 = time.perf_counter()
        adapter.aggregation_groupby()
        groupby_latencies.append((time.perf_counter() - t0) * 1000.0)

    # 2. Aggregations (AVG, MAX views)
    for _ in range(warmup_iters):
        adapter.aggregation_views()

    views_agg_latencies = []
    for _ in range(query_iters):
        t0 = time.perf_counter()
        adapter.aggregation_views()
        views_agg_latencies.append((time.perf_counter() - t0) * 1000.0)

    return {
        "groupby_partner_count": LatencyStats.calculate(groupby_latencies),
        "aggregate_views_stats": LatencyStats.calculate(views_agg_latencies)
    }
