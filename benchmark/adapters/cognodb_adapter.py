import time
from typing import Dict, Any, List
import pandas as pd
from neo4j import GraphDatabase, exceptions
from benchmark.adapters.base import BaseGraphAdapter

class CognoDBAdapter(BaseGraphAdapter):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.uri = config["uri"]
        self.user = config["user"]
        self.password = config["password"]
        self.driver = None

    def connect(self) -> None:
        if self.driver:
            try:
                self.driver.close()
            except Exception:
                pass
        self.driver = GraphDatabase.driver(
            self.uri,
            auth=(self.user, self.password),
            max_connection_lifetime=300,
            max_connection_pool_size=50,
            connection_acquisition_timeout=30.0
        )
        self.driver.verify_connectivity()

    def close(self) -> None:
        if self.driver:
            try:
                self.driver.close()
            except Exception:
                pass
            self.driver = None

    def _execute_query(self, query: str, params: Dict[str, Any] = None, retries: int = 2):
        for attempt in range(retries + 1):
            try:
                with self.driver.session() as session:
                    res = session.run(query, **(params or {}))
                    return list(res)
            except (exceptions.ServiceUnavailable, exceptions.SessionExpired, exceptions.DriverError, OSError) as e:
                if attempt < retries:
                    time.sleep(1.0)
                    self.connect()
                else:
                    raise e

    def clear_database(self) -> None:
        deleted = True
        while deleted:
            try:
                res = self._execute_query(
                    "MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(n) AS cnt"
                )
                cnt = res[0]["cnt"] if res else 0
                if cnt == 0:
                    deleted = False
            except Exception:
                deleted = False

    def create_indexes(self) -> None:
        try:
            self._execute_query("CREATE INDEX twitch_user_id IF NOT EXISTS FOR (u:TwitchUser) ON (u.id)")
        except Exception:
            try:
                self._execute_query("CREATE INDEX ON :TwitchUser(id)")
            except Exception:
                pass
        
        try:
            self._execute_query("CREATE INDEX twitch_user_days IF NOT EXISTS FOR (u:TwitchUser) ON (u.days)")
        except Exception:
            try:
                self._execute_query("CREATE INDEX ON :TwitchUser(days)")
            except Exception:
                pass

    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        records = nodes_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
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
            self._execute_query(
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
                params={"batch": clean_batch}
            )
        return time.perf_counter() - start_time

    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        records = edges_df.to_dict(orient="records")
        start_time = time.perf_counter()
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            clean_batch = [
                {"source": int(r["source"]), "target": int(r["target"])}
                for r in batch
            ]
            self._execute_query(
                """
                UNWIND $batch AS row
                MATCH (s:TwitchUser {id: row.source})
                MATCH (t:TwitchUser {id: row.target})
                CREATE (s)-[:FOLLOWS]->(t)
                """,
                params={"batch": clean_batch}
            )
        return time.perf_counter() - start_time

    def point_lookup(self, node_id: int) -> Any:
        res = self._execute_query(
            "MATCH (u:TwitchUser {id: $id}) RETURN u.id, u.twitch_id, u.views, u.partner",
            params={"id": int(node_id)}
        )
        return res[0] if res else None

    def filtered_lookup(self, min_days: int) -> int:
        res = self._execute_query(
            "MATCH (u:TwitchUser) WHERE u.days > $min_days AND u.mature = true RETURN count(u) AS cnt",
            params={"min_days": int(min_days)}
        )
        return res[0]["cnt"] if res else 0

    def traversal_1hop(self, start_node_id: int) -> int:
        res = self._execute_query(
            "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS]->(f:TwitchUser) RETURN count(f) AS cnt",
            params={"id": int(start_node_id)}
        )
        return res[0]["cnt"] if res else 0

    def traversal_2hop(self, start_node_id: int) -> int:
        res = self._execute_query(
            "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS]->()-[:FOLLOWS]->(f:TwitchUser) WITH DISTINCT f LIMIT 1000 RETURN count(f) AS cnt",
            params={"id": int(start_node_id)}
        )
        return res[0]["cnt"] if res else 0

    def traversal_3hop(self, start_node_id: int) -> int:
        res = self._execute_query(
            "MATCH (s:TwitchUser {id: $id})-[:FOLLOWS]->()-[:FOLLOWS]->()-[:FOLLOWS]->(f:TwitchUser) WITH DISTINCT f LIMIT 1000 RETURN count(f) AS cnt",
            params={"id": int(start_node_id)}
        )
        return res[0]["cnt"] if res else 0

    def aggregation_groupby(self) -> List[Any]:
        res = self._execute_query(
            "MATCH (u:TwitchUser) RETURN u.partner AS partner, count(u) AS count"
        )
        return res

    def aggregation_views(self) -> Dict[str, float]:
        res = self._execute_query(
            "MATCH (u:TwitchUser) RETURN avg(u.views) AS avg_views, max(u.views) AS max_views"
        )
        if res:
            return {"avg_views": res[0]["avg_views"], "max_views": res[0]["max_views"]}
        return {"avg_views": 0.0, "max_views": 0.0}

    def write_edge(self, source_id: int, target_id: int) -> None:
        self._execute_query(
            """
            MATCH (s:TwitchUser {id: $source}), (t:TwitchUser {id: $target})
            MERGE (s)-[:FOLLOWS]->(t)
            """,
            params={"source": int(source_id), "target": int(target_id)}
        )

    def get_footprint(self) -> Dict[str, str]:
        return {
            "instance_tier": self.config.get("tier", "c0"),
            "allocated_specs": self.specs,
            "memory_usage": "Managed Cloud (256 MB c0 ceiling)",
            "disk_usage": "Managed Cloud (1 GB c0 ceiling)"
        }
