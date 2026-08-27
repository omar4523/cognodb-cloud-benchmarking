#!/usr/bin/env python3
"""
Wexa AI - Graph Database Cloud Benchmarking Suite
Main CLI Runner
"""

import argparse
import sys
from benchmark.runner import BenchmarkRunner
from benchmark.config import DB_CONFIGS

def main():
    parser = argparse.ArgumentParser(
        description="Benchmark CognoDB Cloud against other graph database platforms."
    )
    parser.add_argument(
        "--databases",
        nargs="+",
        choices=list(DB_CONFIGS.keys()),
        default=["cognodb", "kuzu"],
        help="List of databases to benchmark (default: cognodb, kuzu)."
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run benchmark across all configured databases."
    )

    args = parser.parse_args()
    selected_dbs = list(DB_CONFIGS.keys()) if args.all else args.databases

    print("===============================================================")
    print("   WEXA AI: GRAPH DATABASE BENCHMARK SUITE (COGNDB & COMPETITORS)")
    print("===============================================================")
    print(f"Target databases: {', '.join(selected_dbs)}")

    runner = BenchmarkRunner(target_dbs=selected_dbs)
    runner.run_all()
    print("\nBenchmark run completed successfully!")

if __name__ == "__main__":
    main()
