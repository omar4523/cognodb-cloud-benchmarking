import time
from typing import Dict, Any, List
import pandas as pd
from neo4j import GraphDatabase
from benchmark.adapters.base import BaseGraphAdapter

class Neo4jAdapter(BaseGraphAdapter):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.uri = config.get("uri", "bolt://localhost:7687")
        self.user = config.get("user", "neo4j")
        self.password = config.get("password", "password")
        self.driver = None

    def connect(self) -> None:
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.driver.verify_connectivity()

    def close(self) -> None:
        if self.driver:
            self.driver.close()

    def clear_database(self) -> None:
        with self.driver.session() as session:
            deleted = True
            while deleted:
                res = session.run(
                    "MATCH (n) WITH n LIMIT 10000 DETACH DELETE n RETURN count(n) AS cnt"
                )
                cnt = res.single()["cnt"]
                if cnt == 0:
                    deleted = False

    def create_indexes(self) -> None:
        with self.driver.session() as session:
            try:
                session.run("CREATE INDEX twitch_user_id IF NOT EXISTS FOR (u:TwitchUser) ON (u.id)")
                session.run("CREATE INDEX twitch_user_days IF NOT EXISTS FOR (u:TwitchUser) ON (u.days)")
            except Exception:
                pass

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        records = nodes_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
        with self.driver.session() as session:
            for i in range(0, len(records), batch_size):
                batch = records[i:i + batch_size]
                clean_batch = [
                    {
                        "id": int(r["id"]),
                        "twitch_id": int(r["twitch_id"]),
                        "days": int(r["days"]),
                        "mature": bool(r["mature"]),
                        "views": int(r["views"]),
                        "partner": bool(r["partner"])
                    }
                    for r in batch
                ]
                session.run(
                    """
                    UNWIND $batch AS row
                    CREATE (u:TwitchUser {
                        id: row.id,
                        twitch_id: row.twitch_id,
                        days: row.days,
                        mature: row.mature,
                        views: row.views,
                        partner: row.partner
                    })
                    """,
                    batch=clean_batch
                )
        return time.perf_counter() - start_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        records = edges_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
        with self.driver.session() as session:
            for i in range(0, len(records), batch_size):
                batch = records[i:i + batch_size]
                clean_batch = [
                    {"source": int(r["source"]), "target": int(r["target"])}
                    for r in batch
                ]
                session.run(
                    """
                    UNWIND $batch AS row
                    MATCH (s:TwitchUser {id: row.source})
                    MATCH (t:TwitchUser {id: row.target})
                    CREATE (s)-[:FOLLOWS]->(t)
                    """,
                    batch=clean_batch
                )
        return time.perf_counter() - start_time

    def point_lookup(self, node_id: int) -> Any:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (u:TwitchUser {id: $id}) RETURN u.id, u.twitch_id, u.views, u.partner",
                id=int(node_id)
            )
            return result.single()

    def filtered_lookup(self, min_days: int) -> int:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (u:TwitchUser) WHERE u.days > $min_days AND u.mature = true RETURN count(u) AS cnt",
                min_days=int(min_days)
            )
            return result.single()["cnt"]

    def traversal_1hop(self, start_node_id: int) -> int:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS]->(f:TwitchUser) RETURN count(f) AS cnt",
                id=int(start_node_id)
            )
            return result.single()["cnt"]

    def traversal_2hop(self, start_node_id: int) -> int:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS*2..2]->(f:TwitchUser) RETURN count(DISTINCT f) AS cnt",
                id=int(start_node_id)
            )
            return result.single()["cnt"]

    def traversal_3hop(self, start_node_id: int) -> int:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS*3..3]->(f:TwitchUser) RETURN count(DISTINCT f) AS cnt",
                id=int(start_node_id)
            )
            return result.single()["cnt"]

    def aggregation_groupby(self) -> List[Any]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (u:TwitchUser) RETURN u.partner AS partner, count(u) AS count"
            )
            return list(result)

    def aggregation_views(self) -> Dict[str, float]:
        with self.driver.session() as session:
            result = session.run(
                "MATCH (u:TwitchUser) RETURN avg(u.views) AS avg_views, max(u.views) AS max_views"
            )
            rec = result.single()
            return {"avg_views": rec["avg_views"], "max_views": rec["max_views"]}

    def write_edge(self, source_id: int, target_id: int) -> None:
        with self.driver.session() as session:
            session.run(
                """
                MATCH (s:TwitchUser {id: $source}), (t:TwitchUser {id: $target})
                MERGE (s)-[:FOLLOWS]->(t)
                """,
                source=int(source_id),
                target=int(target_id)
            )

    def get_footprint(self) -> Dict[str, str]:
        return {
            "instance_tier": self.config.get("tier", "AuraDB Free / Capped"),
            "allocated_specs": self.specs,
            "memory_usage": "JVM Heap + PageCache (capped at 512MB-1GB)",
            "disk_usage": "Native Store Files"
        }
