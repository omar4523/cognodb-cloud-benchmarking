from abc import ABC, abstractmethod
from typing import Dict, Any, List
import pandas as pd

class BaseGraphAdapter(ABC):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get("name", "Unknown DB")
        self.specs = config.get("specs", "Unknown Specs")

    @abstractmethod
    def connect(self) -> None:
        """Establish database connection."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close database connection."""
        pass

    @abstractmethod
    def clear_database(self) -> None:
        """Wipe all nodes and edges to prepare for a fresh run."""
        pass

    @abstractmethod
    def create_indexes(self) -> None:
        """Create primary key and benchmark filter indexes."""
        pass

    @abstractmethod
    def load_nodes(self, nodes_df: pd.DataFrame, batch_size: int = 2000) -> float:
        """Load nodes into database. Returns wall-clock time in seconds."""
        pass

    @abstractmethod
    def load_edges(self, edges_df: pd.DataFrame, batch_size: int = 2000) -> float:
        """Load edges into database. Returns wall-clock time in seconds."""
        pass

    @abstractmethod
    def point_lookup(self, node_id: int) -> Any:
        """Point lookup by primary key ID."""
        pass

    @abstractmethod
    def filtered_lookup(self, min_days: int) -> int:
        """Filtered lookup on property: WHERE days > min_days AND mature = true."""
        pass

    @abstractmethod
    def traversal_1hop(self, start_node_id: int) -> int:
        """1-hop neighbor traversal."""
        pass

    @abstractmethod
    def traversal_2hop(self, start_node_id: int) -> int:
        """2-hop neighbor traversal."""
        pass

    @abstractmethod
    def traversal_3hop(self, start_node_id: int) -> int:
        """3-hop neighbor traversal."""
        pass

    @abstractmethod
    def aggregation_groupby(self) -> List[Any]:
        """Aggregate count grouped by partner status."""
        pass

    @abstractmethod
    def aggregation_views(self) -> Dict[str, float]:
        """Aggregate AVG(views) and MAX(views)."""
        pass

    @abstractmethod
    def write_edge(self, source_id: int, target_id: int) -> None:
        """Insert a single new relationship (used in mixed read/write workload)."""
        pass

    @abstractmethod
    def get_footprint(self) -> Dict[str, str]:
        """Return observable storage and memory footprint info."""
        pass
