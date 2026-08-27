import time
import random
import concurrent.futures
from typing import Dict, Any, List
from benchmark.adapters.base import BaseGraphAdapter
from benchmark.metrics import LatencyStats

def _worker_task(adapter: BaseGraphAdapter, sample_nodes: List[int], total_nodes: int, read_ratio: float, duration_sec: float):
    deadline = time.perf_counter() + duration_sec
    latencies = []
    ops_completed = 0
    errors = 0

    while time.perf_counter() < deadline:
        is_read = random.random() < read_ratio
        t0 = time.perf_counter()
        try:
            if is_read:
                node_id = random.choice(sample_nodes)
                adapter.traversal_1hop(node_id)
            else:
                src = random.randint(0, total_nodes - 1)
                tgt = random.randint(0, total_nodes - 1)
                if src != tgt:
                    adapter.write_edge(src, tgt)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies.append(elapsed_ms)
            ops_completed += 1
        except Exception as e:
            errors += 1

    return ops_completed, latencies, errors

def run_mixed_workload(
    adapter: BaseGraphAdapter,
    sample_nodes: List[int],
    total_nodes: int,
    concurrency_levels: List[int] = [1, 10, 40],
    read_ratio: float = 0.8,
    duration_per_level: float = 8.0
) -> Dict[str, Any]:
    print(f"[{adapter.name}] Running concurrent read/write workload (Concurrency sweeps: {concurrency_levels})...")
    results = {}

    for c in concurrency_levels:
        print(f"[{adapter.name}] -> Testing concurrency level = {c} clients for {duration_per_level}s...")
        t_start = time.perf_counter()
        
        all_latencies = []
        total_ops = 0
        total_errors = 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=c) as executor:
            futures = [
                executor.submit(
                    _worker_task,
                    adapter,
                    sample_nodes,
                    total_nodes,
                    read_ratio,
                    duration_per_level
                )
                for _ in range(c)
            ]
            for f in concurrent.futures.as_completed(futures):
                ops, lats, errs = f.result()
                total_ops += ops
                all_latencies.extend(lats)
                total_errors += errs

        wall_duration = time.perf_counter() - t_start
        qps = total_ops / wall_duration if wall_duration > 0 else 0

        stats = LatencyStats.calculate(all_latencies)
        results[f"concurrency_{c}"] = {
            "concurrency": c,
            "read_write_mix": f"{int(read_ratio*100)}% Read / {int((1-read_ratio)*100)}% Write",
            "duration_sec": round(wall_duration, 2),
            "completed_operations": total_ops,
            "errors": total_errors,
            "throughput_qps": round(qps, 2),
            "latency_p50_ms": stats["p50"],
            "latency_p95_ms": stats["p95"],
            "latency_p99_ms": stats["p99"]
        }

    return results
