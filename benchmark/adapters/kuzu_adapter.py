import time
import shutil
import threading
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
import kuzu
from benchmark.adapters.base import BaseGraphAdapter

class KuzuAdapter(BaseGraphAdapter):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.db_path = config["db_path"]
        self.buffer_pool_size = config.get("buffer_pool_size", 256 * 1024 * 1024)
        self.max_num_threads = config.get("max_num_threads", 1)
        self.db = None
        self._local = threading.local()
        self._write_lock = threading.Lock()

    def _get_conn(self) -> kuzu.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = kuzu.Connection(self.db)
        return self._local.conn

    def connect(self) -> None:
        self.db = kuzu.Database(
            self.db_path,
            buffer_pool_size=self.buffer_pool_size,
            max_num_threads=self.max_num_threads
        )
        self._local = threading.local()

    def close(self) -> None:
        self._local = threading.local()
        self.db = None

    def clear_database(self) -> None:
        conn = self._get_conn()
        try:
            conn.execute("DROP TABLE IF EXISTS FOLLOWS")
        except Exception:
            pass
        try:
            conn.execute("DROP TABLE IF EXISTS TwitchUser")
        except Exception:
            pass

        conn.execute(
            """
            CREATE NODE TABLE TwitchUser(
                id INT64,
                twitch_id INT64,
                days INT64,
                mature BOOLEAN,
                views INT64,
                partner BOOLEAN,
                PRIMARY KEY (id)
            )
            """
        )
        conn.execute("CREATE REL TABLE FOLLOWS(FROM TwitchUser TO TwitchUser)")

    def create_indexes(self) -> None:
        pass

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        conn = self._get_conn()
        temp_csv = Path(self.db_path).parent / "temp_kuzu_nodes.csv"
        nodes_df.to_csv(temp_csv, index=False)
        
        start_time = time.perf_counter()
        conn.execute(f'COPY TwitchUser FROM "{temp_csv.as_posix()}" (HEADER=true)')
        wall_time = time.perf_counter() - start_time
        
        if temp_csv.exists():
            temp_csv.unlink()
        return wall_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        conn = self._get_conn()
        temp_csv = Path(self.db_path).parent / "temp_kuzu_edges.csv"
        edges_df.to_csv(temp_csv, index=False)
        
        start_time = time.perf_counter()
        conn.execute(f'COPY FOLLOWS FROM "{temp_csv.as_posix()}" (HEADER=true)')
        wall_time = time.perf_counter() - start_time
        
        if temp_csv.exists():
            temp_csv.unlink()
        return wall_time

    def point_lookup(self, node_id: int) -> Any:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (u:TwitchUser) WHERE u.id = $id RETURN u.id, u.twitch_id, u.views, u.partner",
            {"id": int(node_id)}
        )
        return res.get_next() if res.has_next() else None

    def filtered_lookup(self, min_days: int) -> int:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (u:TwitchUser) WHERE u.days > $min_days AND u.mature = true RETURN count(u)",
            {"min_days": int(min_days)}
        )
        return res.get_next()[0]

    def traversal_1hop(self, start_node_id: int) -> int:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (s:TwitchUser)-[:FOLLOWS]->(f:TwitchUser) WHERE s.id = $id RETURN count(f)",
            {"id": int(start_node_id)}
        )
        return res.get_next()[0]

    def traversal_2hop(self, start_node_id: int) -> int:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (s:TwitchUser)-[:FOLLOWS]->()-[:FOLLOWS]->(f:TwitchUser) WHERE s.id = $id WITH DISTINCT f LIMIT 1000 RETURN count(f)",
            {"id": int(start_node_id)}
        )
        return res.get_next()[0]

    def traversal_3hop(self, start_node_id: int) -> int:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (s:TwitchUser)-[:FOLLOWS]->()-[:FOLLOWS]->()-[:FOLLOWS]->(f:TwitchUser) WHERE s.id = $id WITH DISTINCT f LIMIT 1000 RETURN count(f)",
            {"id": int(start_node_id)}
        )
        return res.get_next()[0]

    def aggregation_groupby(self) -> List[Any]:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (u:TwitchUser) RETURN u.partner AS partner, count(u) AS cnt"
        )
        rows = []
        while res.has_next():
            rows.append(res.get_next())
        return rows

    def aggregation_views(self) -> Dict[str, float]:
        conn = self._get_conn()
        res = conn.execute(
            "MATCH (u:TwitchUser) RETURN avg(u.views), max(u.views)"
        )
        row = res.get_next()
        return {"avg_views": row[0], "max_views": row[1]}

    def write_edge(self, source_id: int, target_id: int) -> None:
        with self._write_lock:
            conn = self._get_conn()
            conn.execute(
                """
                MATCH (s:TwitchUser), (t:TwitchUser)
                WHERE s.id = $source AND t.id = $target
                CREATE (s)-[:FOLLOWS]->(t)
                """,
                {"source": int(source_id), "target": int(target_id)}
            )

    def get_footprint(self) -> Dict[str, str]:
        db_p = Path(self.db_path)
        disk_bytes = sum(f.stat().st_size for f in db_p.glob('**/*') if f.is_file()) if db_p.exists() else 0
        return {
            "instance_tier": "Embedded (Buffer Capped)",
            "allocated_specs": self.specs,
            "memory_usage": f"Capped Buffer Pool: {self.buffer_pool_size / (1024*1024):.1f} MB",
            "disk_usage": f"{disk_bytes / (1024*1024):.2f} MB on disk"
        }
