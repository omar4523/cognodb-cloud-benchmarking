import numpy as np
from typing import List, Dict, Any

class LatencyStats:
    @staticmethod
    def calculate(latencies_ms: List[float]) -> Dict[str, float]:
        """Calculate statistical metrics from a list of latencies in milliseconds."""
        if not latencies_ms:
            return {
                "count": 0,
                "p50": 0.0,
                "p95": 0.0,
                "p99": 0.0,
                "mean": 0.0,
                "min": 0.0,
                "max": 0.0,
                "std": 0.0
            }
        
        arr = np.array(latencies_ms)
        return {
            "count": len(arr),
            "p50": round(float(np.percentile(arr, 50)), 2),
            "p95": round(float(np.percentile(arr, 95)), 2),
            "p99": round(float(np.percentile(arr, 99)), 2),
            "mean": round(float(np.mean(arr)), 2),
            "min": round(float(np.min(arr)), 2),
            "max": round(float(np.max(arr)), 2),
            "std": round(float(np.std(arr)), 2)
        }

class BenchmarkResult:
    def __init__(self, db_id: str, db_name: str, specs: str):
        self.db_id = db_id
        self.db_name = db_name
        self.specs = specs
        self.ingestion = {}
        self.traversals = {}
        self.lookups = {}
        self.aggregations = {}
        self.mixed = {}
        self.footprint = {}
        self.errors = []
        self.caveats = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "db_id": self.db_id,
            "db_name": self.db_name,
            "specs": self.specs,
            "ingestion": self.ingestion,
            "traversals": self.traversals,
            "lookups": self.lookups,
            "aggregations": self.aggregations,
            "mixed": self.mixed,
            "footprint": self.footprint,
            "errors": self.errors,
            "caveats": self.caveats
        }
