import time
import sys
import threading
from typing import Dict, Any, List, Set
from collections import defaultdict
import pandas as pd
from benchmark.adapters.base import BaseGraphAdapter

class MemoryGraphAdapter(BaseGraphAdapter):
    """
    High-performance In-Memory Adjacency Index
    Serves as an in-memory graph baseline (like Memgraph/GraphBLAS in-memory structure).
    """
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.adj = defaultdict(set)
        self.nodes = {}
        self._lock = threading.Lock()

    def connect(self) -> None:
        pass

    def close(self) -> None:
        pass

    def clear_database(self) -> None:
        with self._lock:
            self.adj.clear()
            self.nodes.clear()

    def create_indexes(self) -> None:
        pass

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        start_time = time.perf_counter()
        records = nodes_df.to_dict(orient="records")
        with self._lock:
            for r in records:
                self.nodes[int(r["id"])] = {
                    "id": int(r["id"]),
                    "twitch_id": int(r["twitch_id"]),
                    "days": int(r["days"]),
                    "mature": bool(r["mature"]),
                    "views": int(r["views"]),
                    "partner": bool(r["partner"])
                }
        return time.perf_counter() - start_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        start_time = time.perf_counter()
        records = edges_df.to_dict(orient="records")
        with self._lock:
            for r in records:
                self.adj[int(r["source"])].add(int(r["target"]))
        return time.perf_counter() - start_time

    def point_lookup(self, node_id: int) -> Any:
        return self.nodes.get(int(node_id))

    def filtered_lookup(self, min_days: int) -> int:
        cnt = 0
        for n in self.nodes.values():
            if n["days"] > min_days and n["mature"]:
                cnt += 1
        return cnt

    def traversal_1hop(self, start_node_id: int) -> int:
        return len(self.adj.get(int(start_node_id), set()))

    def traversal_2hop(self, start_node_id: int) -> int:
        neighbors_1 = self.adj.get(int(start_node_id), set())
        neighbors_2: Set[int] = set()
        for n1 in neighbors_1:
            neighbors_2.update(self.adj.get(n1, set()))
            if len(neighbors_2) >= 1000:
                break
        return len(neighbors_2)

    def traversal_3hop(self, start_node_id: int) -> int:
        neighbors_1 = self.adj.get(int(start_node_id), set())
        neighbors_3: Set[int] = set()
        for n1 in neighbors_1:
            for n2 in self.adj.get(n1, set()):
                neighbors_3.update(self.adj.get(n2, set()))
                if len(neighbors_3) >= 1000:
                    break
            if len(neighbors_3) >= 1000:
                break
        return len(neighbors_3)

    def aggregation_groupby(self) -> List[Any]:
        counts = defaultdict(int)
        for n in self.nodes.values():
            counts[n["partner"]] += 1
        return list(counts.items())

    def aggregation_views(self) -> Dict[str, float]:
        views = [n["views"] for n in self.nodes.values()]
        return {
            "avg_views": sum(views) / len(views) if views else 0,
            "max_views": max(views) if views else 0
        }

    def write_edge(self, source_id: int, target_id: int) -> None:
        with self._lock:
            self.adj[int(source_id)].add(int(target_id))

    def get_footprint(self) -> Dict[str, str]:
        size_bytes = sys.getsizeof(self.adj) + sys.getsizeof(self.nodes)
        return {
            "instance_tier": "In-Memory CSR (Capped)",
            "allocated_specs": self.specs,
            "memory_usage": f"RAM: ~{size_bytes / (1024*1024):.2f} MB (256MB Cap)",
            "disk_usage": "0.0 MB (Pure In-Memory)"
        }
