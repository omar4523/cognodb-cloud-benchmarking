import json
from pathlib import Path
from typing import Dict, Any, List
import matplotlib.pyplot as plt
import pandas as pd
from tabulate import tabulate

# Configure clean, professional plotting style
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.size"] = 11

def generate_charts(results: Dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    db_names = [res["db_name"] for res in results.values()]
    db_keys = list(results.keys())

    # 1. Ingestion Throughput Chart
    try:
        nodes_per_sec = [results[k]["ingestion"].get("nodes_per_sec", 0) for k in db_keys]
        edges_per_sec = [results[k]["ingestion"].get("edges_per_sec", 0) for k in db_keys]

        fig, ax = plt.subplots(figsize=(9, 5))
        x = range(len(db_names))
        width = 0.35
        ax.bar([p - width/2 for p in x], nodes_per_sec, width, label="Nodes / sec", color="#2b5c8f")
        ax.bar([p + width/2 for p in x], edges_per_sec, width, label="Edges / sec", color="#4fa8d1")
        ax.set_xticks(x)
        ax.set_xticklabels(db_names, fontweight="bold")
        ax.set_ylabel("Throughput (items / sec)")
        ax.set_title("Data Ingestion Throughput (Higher is better)", fontsize=13, fontweight="bold", pad=15)
        ax.legend()
        plt.tight_layout()
        plt.savefig(output_dir / "ingestion_throughput.png", dpi=200)
        plt.close()
    except Exception as e:
        print(f"Error plotting ingestion: {e}")

    # 2. Traversal Latency (p50 and p95 across 1-hop, 2-hop, 3-hop)
    try:
        fig, axes = plt.subplots(1, 3, figsize=(16, 5))
        for idx, hop in enumerate(["1_hop", "2_hop", "3_hop"]):
            ax = axes[idx]
            p50_vals = [results[k]["traversals"].get(hop, {}).get("p50", 0) for k in db_keys]
            p95_vals = [results[k]["traversals"].get(hop, {}).get("p95", 0) for k in db_keys]
            x = range(len(db_names))
            width = 0.35
            ax.bar([p - width/2 for p in x], p50_vals, width, label="p50 (median)", color="#388e3c")
            ax.bar([p + width/2 for p in x], p95_vals, width, label="p95", color="#81c784")
            ax.set_xticks(x)
            ax.set_xticklabels(db_names, rotation=15, ha="right", fontsize=9)
            ax.set_ylabel("Latency (ms)")
            ax.set_title(f"{hop.replace('_', '-').upper()} Latency (ms)", fontweight="bold")
            if idx == 0:
                ax.legend()
        plt.suptitle("Graph Traversal Latency (Lower is better)", fontsize=14, fontweight="bold", y=1.02)
        plt.tight_layout()
        plt.savefig(output_dir / "traversal_latency.png", dpi=200)
        plt.close()
    except Exception as e:
        print(f"Error plotting traversals: {e}")

    # 3. Lookups Latency (Point & Filtered)
    try:
        fig, ax = plt.subplots(figsize=(10, 5))
        point_p50 = [results[k]["lookups"].get("point_lookup", {}).get("p50", 0) for k in db_keys]
        filtered_p50 = [results[k]["lookups"].get("filtered_lookup", {}).get("p50", 0) for k in db_keys]
        x = range(len(db_names))
        width = 0.35
        ax.bar([p - width/2 for p in x], point_p50, width, label="Point Lookup p50 (ms)", color="#e65100")
        ax.bar([p + width/2 for p in x], filtered_p50, width, label="Filtered Lookup p50 (ms)", color="#ffb74d")
        ax.set_xticks(x)
        ax.set_xticklabels(db_names, fontweight="bold")
        ax.set_ylabel("Latency (ms)")
        ax.set_title("Lookup Query Latency (Lower is better)", fontsize=13, fontweight="bold", pad=15)
        ax.legend()
        plt.tight_layout()
        plt.savefig(output_dir / "lookup_latency.png", dpi=200)
        plt.close()
    except Exception as e:
        print(f"Error plotting lookups: {e}")

    # 4. Mixed Concurrency Scaling (QPS)
    try:
        fig, ax = plt.subplots(figsize=(9, 5))
        concurrency_levels = [1, 10, 40]
        markers = ['o', 's', '^', 'D', 'v']
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
        for i, k in enumerate(db_keys):
            qps_vals = [
                results[k]["mixed"].get(f"concurrency_{c}", {}).get("throughput_qps", 0)
                for c in concurrency_levels
            ]
            ax.plot(concurrency_levels, qps_vals, marker=markers[i % len(markers)],
                    linewidth=2.2, label=results[k]["db_name"], color=colors[i % len(colors)])
        ax.set_xlabel("Concurrent Client Workers")
        ax.set_ylabel("Throughput (QPS)")
        ax.set_title("Mixed Read/Write Concurrency Scaling (Higher is better)", fontsize=13, fontweight="bold", pad=15)
        ax.set_xticks(concurrency_levels)
        ax.legend()
        plt.tight_layout()
        plt.savefig(output_dir / "mixed_concurrency_qps.png", dpi=200)
        plt.close()
    except Exception as e:
        print(f"Error plotting mixed concurrency: {e}")

def format_markdown_tables(results: Dict[str, Any]) -> str:
    """Generate Markdown results matrix for the README."""
    lines = []
    
    # 1. Ingestion Table
    lines.append("### 1. Data Ingestion Performance")
    headers = ["Database", "Instance Specs", "Nodes / sec", "Edges / sec", "Total Load Time (s)"]
    rows = []
    for k, v in results.items():
        ing = v.get("ingestion", {})
        rows.append([
            v["db_name"],
            v["specs"],
            f"{ing.get('nodes_per_sec', 0):,.1f}",
            f"{ing.get('edges_per_sec', 0):,.1f}",
            f"{ing.get('total_wall_clock_time_sec', 0):.2f}s"
        ])
    lines.append(tabulate(rows, headers=headers, tablefmt="github"))
    lines.append("\n")

    # 2. Traversals Table
    lines.append("### 2. Graph Traversal Latency (ms)")
    headers = ["Database", "1-Hop (p50 / p95)", "2-Hop (p50 / p95)", "3-Hop (p50 / p95)"]
    rows = []
    for k, v in results.items():
        trav = v.get("traversals", {})
        h1 = f"{trav.get('1_hop', {}).get('p50', 0)} / {trav.get('1_hop', {}).get('p95', 0)} ms"
        h2 = f"{trav.get('2_hop', {}).get('p50', 0)} / {trav.get('2_hop', {}).get('p95', 0)} ms"
        h3 = f"{trav.get('3_hop', {}).get('p50', 0)} / {trav.get('3_hop', {}).get('p95', 0)} ms"
        rows.append([v["db_name"], h1, h2, h3])
    lines.append(tabulate(rows, headers=headers, tablefmt="github"))
    lines.append("\n")

    # 3. Lookups & Aggregations Table
    lines.append("### 3. Lookups & Aggregations Latency (ms)")
    headers = ["Database", "Point Lookup (p50/p95)", "Filtered Lookup (p50/p95)", "Group-By (p50/p95)", "Views Agg (p50/p95)"]
    rows = []
    for k, v in results.items():
        look = v.get("lookups", {})
        agg = v.get("aggregations", {})
        p_pt = f"{look.get('point_lookup', {}).get('p50', 0)} / {look.get('point_lookup', {}).get('p95', 0)} ms"
        p_fl = f"{look.get('filtered_lookup', {}).get('p50', 0)} / {look.get('filtered_lookup', {}).get('p95', 0)} ms"
        p_gb = f"{agg.get('groupby_partner_count', {}).get('p50', 0)} / {agg.get('groupby_partner_count', {}).get('p95', 0)} ms"
        p_va = f"{agg.get('aggregate_views_stats', {}).get('p50', 0)} / {agg.get('aggregate_views_stats', {}).get('p95', 0)} ms"
        rows.append([v["db_name"], p_pt, p_fl, p_gb, p_va])
    lines.append(tabulate(rows, headers=headers, tablefmt="github"))
    lines.append("\n")

    # 4. Mixed Concurrency Scaling Table
    lines.append("### 4. Mixed Concurrent Read/Write Workload (QPS & Latency)")
    headers = ["Database", "1 Client QPS (p50)", "10 Clients QPS (p50)", "40 Clients QPS (p50)"]
    rows = []
    for k, v in results.items():
        mix = v.get("mixed", {})
        c1 = f"{mix.get('concurrency_1', {}).get('throughput_qps', 0)} QPS ({mix.get('concurrency_1', {}).get('latency_p50_ms', 0)} ms)"
        c10 = f"{mix.get('concurrency_10', {}).get('throughput_qps', 0)} QPS ({mix.get('concurrency_10', {}).get('latency_p50_ms', 0)} ms)"
        c40 = f"{mix.get('concurrency_40', {}).get('throughput_qps', 0)} QPS ({mix.get('concurrency_40', {}).get('latency_p50_ms', 0)} ms)"
        rows.append([v["db_name"], c1, c10, c40])
    lines.append(tabulate(rows, headers=headers, tablefmt="github"))
    lines.append("\n")

    # 5. Resource Footprint Table
    lines.append("### 5. Observable Resource Footprint")
    headers = ["Database", "Instance / Tier", "Configured Limit", "Memory Usage", "Disk / Storage Usage"]
    rows = []
    for k, v in results.items():
        fp = v.get("footprint", {})
        rows.append([
            v["db_name"],
            fp.get("instance_tier", "Entry Tier"),
            v["specs"],
            fp.get("memory_usage", "Not observable"),
            fp.get("disk_usage", "Not observable")
        ])
    lines.append(tabulate(rows, headers=headers, tablefmt="github"))
    
    return "\n".join(lines)
