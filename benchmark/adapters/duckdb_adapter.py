import time
import shutil
import threading
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
import duckdb
from benchmark.adapters.base import BaseGraphAdapter

class DuckDBGraphAdapter(BaseGraphAdapter):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.db_path = config.get("db_path", "duckdb_benchmark.db")
        self.memory_limit = config.get("memory_limit", "256MB")
        self.threads = config.get("threads", 1)
        self.conn = None
        self._write_lock = threading.Lock()

    def connect(self) -> None:
        self.conn = duckdb.connect(self.db_path)
        self.conn.execute(f"SET memory_limit = '{self.memory_limit}'")
        self.conn.execute(f"SET threads = {self.threads}")

    def close(self) -> None:
        if self.conn:
            self.conn.close()
            self.conn = None

    def clear_database(self) -> None:
        self.close()
        p = Path(self.db_path)
        if p.exists():
            p.unlink(missing_ok=True)
        self.connect()
        self.conn.execute(
            """
            CREATE TABLE TwitchUser (
                id BIGINT PRIMARY KEY,
                twitch_id BIGINT,
                days BIGINT,
                mature BOOLEAN,
                views BIGINT,
                partner BOOLEAN
            );
            """
        )
        self.conn.execute(
            """
            CREATE TABLE follows (
                source BIGINT,
                target BIGINT
            );
            """
        )

    def create_indexes(self) -> None:
        self.conn.execute("CREATE INDEX idx_follows_src ON follows (source);")
        self.conn.execute("CREATE INDEX idx_follows_tgt ON follows (target);")
        self.conn.execute("CREATE INDEX idx_user_days ON TwitchUser (days);")

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        temp_csv = Path(self.db_path).parent / "temp_duck_nodes.csv"
        nodes_df.to_csv(temp_csv, index=False)
        start_time = time.perf_counter()
        self.conn.execute(f"INSERT INTO TwitchUser SELECT * FROM read_csv_auto('{temp_csv.as_posix()}');")
        wall_time = time.perf_counter() - start_time
        if temp_csv.exists():
            temp_csv.unlink()
        return wall_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        temp_csv = Path(self.db_path).parent / "temp_duck_edges.csv"
        edges_df.to_csv(temp_csv, index=False)
        start_time = time.perf_counter()
        self.conn.execute(f"INSERT INTO follows SELECT * FROM read_csv_auto('{temp_csv.as_posix()}');")
        wall_time = time.perf_counter() - start_time
        if temp_csv.exists():
            temp_csv.unlink()
        return wall_time

    def point_lookup(self, node_id: int) -> Any:
        res = self.conn.execute(
            "SELECT id, twitch_id, views, partner FROM TwitchUser WHERE id = ?",
            [int(node_id)]
        ).fetchone()
        return res

    def filtered_lookup(self, min_days: int) -> int:
        res = self.conn.execute(
            "SELECT count(*) FROM TwitchUser WHERE days > ? AND mature = true",
            [int(min_days)]
        ).fetchone()
        return res[0]

    def traversal_1hop(self, start_node_id: int) -> int:
        res = self.conn.execute(
            "SELECT count(*) FROM follows WHERE source = ?",
            [int(start_node_id)]
        ).fetchone()
        return res[0]

    def traversal_2hop(self, start_node_id: int) -> int:
        res = self.conn.execute(
            """
            SELECT count(DISTINCT f2.target)
            FROM follows f1
            JOIN follows f2 ON f1.target = f2.source
            WHERE f1.source = ?
            LIMIT 1000;
            """,
            [int(start_node_id)]
        ).fetchone()
        return res[0]

    def traversal_3hop(self, start_node_id: int) -> int:
        res = self.conn.execute(
            """
            SELECT count(DISTINCT f3.target)
            FROM follows f1
            JOIN follows f2 ON f1.target = f2.source
            JOIN follows f3 ON f2.target = f3.source
            WHERE f1.source = ?
            LIMIT 1000;
            """,
            [int(start_node_id)]
        ).fetchone()
        return res[0]

    def aggregation_groupby(self) -> List[Any]:
        res = self.conn.execute(
            "SELECT partner, count(*) FROM TwitchUser GROUP BY partner;"
        ).fetchall()
        return res

    def aggregation_views(self) -> Dict[str, float]:
        res = self.conn.execute(
            "SELECT avg(views), max(views) FROM TwitchUser;"
        ).fetchone()
        return {"avg_views": res[0], "max_views": res[1]}

    def write_edge(self, source_id: int, target_id: int) -> None:
        with self._write_lock:
            self.conn.execute(
                "INSERT INTO follows VALUES (?, ?);",
                [int(source_id), int(target_id)]
            )

    def get_footprint(self) -> Dict[str, str]:
        p = Path(self.db_path)
        disk_bytes = p.stat().st_size if p.exists() else 0
        return {
            "instance_tier": "Embedded Columnar (Capped)",
            "allocated_specs": self.specs,
            "memory_usage": f"Capped RAM: {self.memory_limit}",
            "disk_usage": f"{disk_bytes / (1024*1024):.2f} MB on disk"
        }
