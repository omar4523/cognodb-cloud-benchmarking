import time
from typing import Dict, Any, List
import pandas as pd
from arango import ArangoClient
from benchmark.adapters.base import BaseGraphAdapter

class ArangoDBAdapter(BaseGraphAdapter):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.url = config.get("url", "http://localhost:8529")
        self.user = config.get("user", "root")
        self.password = config.get("password", "rootpassword")
        self.db_name = config.get("db_name", "benchmark_db")
        self.client = None
        self.db = None

    def connect(self) -> None:
        self.client = ArangoClient(hosts=self.url)
        sys_db = self.client.db("_system", username=self.user, password=self.password)
        if not sys_db.has_database(self.db_name):
            sys_db.create_database(self.db_name)
        self.db = self.client.db(self.db_name, username=self.user, password=self.password)

    def close(self) -> None:
        self.client = None
        self.db = None

    def clear_database(self) -> None:
        if self.db.has_graph("twitch_graph"):
            self.db.delete_graph("twitch_graph", drop_collections=True)
        if self.db.has_collection("TwitchUser"):
            self.db.delete_collection("TwitchUser")
        if self.db.has_collection("follows"):
            self.db.delete_collection("follows")
            
        self.db.create_collection("TwitchUser")
        self.db.create_collection("follows", edge=True)
        self.db.create_graph("twitch_graph", edge_definitions=[{
            "edge_collection": "follows",
            "from_vertex_collections": ["TwitchUser"],
            "to_vertex_collections": ["TwitchUser"]
        }])

    def create_indexes(self) -> None:
        col = self.db.collection("TwitchUser")
        col.add_persistent_index(fields=["id"], unique=True)
        col.add_persistent_index(fields=["days", "mature"])

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        col = self.db.collection("TwitchUser")
        records = nodes_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            docs = [
                {
                    "_key": str(r["id"]),
                    "id": int(r["id"]),
                    "twitch_id": int(r["twitch_id"]),
                    "days": int(r["days"]),
                    "mature": bool(r["mature"]),
                    "views": int(r["views"]),
                    "partner": bool(r["partner"])
                }
                for r in batch
            ]
            col.insert_many(docs)
        return time.perf_counter() - start_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        col = self.db.collection("follows")
        records = edges_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            docs = [
                {
                    "_from": f"TwitchUser/{r['source']}",
                    "_to": f"TwitchUser/{r['target']}"
                }
                for r in batch
            ]
            col.insert_many(docs)
        return time.perf_counter() - start_time

    def point_lookup(self, node_id: int) -> Any:
        cursor = self.db.aql.execute(
            "FOR u IN TwitchUser FILTER u.id == @id RETURN {id: u.id, twitch_id: u.twitch_id, views: u.views, partner: u.partner}",
            bind_vars={"id": int(node_id)}
        )
        return list(cursor)

    def filtered_lookup(self, min_days: int) -> int:
        cursor = self.db.aql.execute(
            "FOR u IN TwitchUser FILTER u.days > @min_days AND u.mature == true COLLECT WITH COUNT INTO cnt RETURN cnt",
            bind_vars={"min_days": int(min_days)}
        )
        return list(cursor)[0]

    def traversal_1hop(self, start_node_id: int) -> int:
        cursor = self.db.aql.execute(
            "FOR v IN 1..1 OUTBOUND CONCAT('TwitchUser/', @id) GRAPH 'twitch_graph' COLLECT WITH COUNT INTO cnt RETURN cnt",
            bind_vars={"id": str(start_node_id)}
        )
        return list(cursor)[0]

    def traversal_2hop(self, start_node_id: int) -> int:
        cursor = self.db.aql.execute(
            "FOR v IN 2..2 OUTBOUND CONCAT('TwitchUser/', @id) GRAPH 'twitch_graph' OPTIONS {uniqueVertices: 'global'} COLLECT WITH COUNT INTO cnt RETURN cnt",
            bind_vars={"id": str(start_node_id)}
        )
        return list(cursor)[0]

    def traversal_3hop(self, start_node_id: int) -> int:
        cursor = self.db.aql.execute(
            "FOR v IN 3..3 OUTBOUND CONCAT('TwitchUser/', @id) GRAPH 'twitch_graph' OPTIONS {uniqueVertices: 'global'} COLLECT WITH COUNT INTO cnt RETURN cnt",
            bind_vars={"id": str(start_node_id)}
        )
        return list(cursor)[0]

    def aggregation_groupby(self) -> List[Any]:
        cursor = self.db.aql.execute(
            "FOR u IN TwitchUser COLLECT partner = u.partner WITH COUNT INTO cnt RETURN {partner: partner, count: cnt}"
        )
        return list(cursor)

    def aggregation_views(self) -> Dict[str, float]:
        cursor = self.db.aql.execute(
            """
            LET avg_v = AVERAGE(FOR u IN TwitchUser RETURN u.views)
            LET max_v = MAX(FOR u IN TwitchUser RETURN u.views)
            RETURN {avg_views: avg_v, max_views: max_v}
            """
        )
        return list(cursor)[0]

    def write_edge(self, source_id: int, target_id: int) -> None:
        self.db.aql.execute(
            """
            UPSERT { _from: CONCAT('TwitchUser/', @src), _to: CONCAT('TwitchUser/', @tgt) }
            INSERT { _from: CONCAT('TwitchUser/', @src), _to: CONCAT('TwitchUser/', @tgt) }
            UPDATE {}
            IN follows
            """,
            bind_vars={"src": str(source_id), "tgt": str(target_id)}
        )

    def get_footprint(self) -> Dict[str, str]:
        return {
            "instance_tier": self.config.get("tier", "Docker (Capped)"),
            "allocated_specs": self.specs,
            "memory_usage": "RocksDB Engine (256 MB Capped)",
            "disk_usage": "ArangoDB Collections Storage"
        }
