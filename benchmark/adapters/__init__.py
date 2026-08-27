from typing import Dict, Any
from benchmark.adapters.base import BaseGraphAdapter
from benchmark.adapters.cognodb_adapter import CognoDBAdapter
from benchmark.adapters.kuzu_adapter import KuzuAdapter
from benchmark.adapters.duckdb_adapter import DuckDBGraphAdapter
from benchmark.adapters.memory_graph_adapter import MemoryGraphAdapter
from benchmark.adapters.neo4j_adapter import Neo4jAdapter
from benchmark.adapters.memgraph_adapter import MemgraphAdapter
from benchmark.adapters.arangodb_adapter import ArangoDBAdapter

ADAPTERS = {
    "cognodb": CognoDBAdapter,
    "kuzu": KuzuAdapter,
    "duckdb": DuckDBGraphAdapter,
    "memory_graph": MemoryGraphAdapter,
    "neo4j": Neo4jAdapter,
    "memgraph": MemgraphAdapter,
    "arangodb": ArangoDBAdapter
}

def get_adapter(db_id: str, config: Dict[str, Any]) -> BaseGraphAdapter:
    if db_id not in ADAPTERS:
        raise ValueError(f"Unknown database adapter: {db_id}. Available: {list(ADAPTERS.keys())}")
    return ADAPTERS[db_id](config)
