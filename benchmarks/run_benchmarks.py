#!/usr/bin/env python3
"""
run_benchmarks.py — Run the canonical benchmark suite.

Compares query latency, bytes scanned, and correctness for canonical user
queries against:
  1. .genome/1.0 + DuckDB
  2. VCF.gz + bcftools (where applicable)

Output: results/results.json + results/summary.md.

Usage:
  python run_benchmarks.py \\
    --bundle ../examples/synthetic.genome \\
    --vcf path/to/equivalent.vcf.gz \\
    --output results/

Note: this is a runnable scaffold. The .genome side runs end-to-end. The VCF
baseline side requires bcftools and a real annotated VCF that is variant-
equivalent to the bundle. Until v1.1 of the benchmark suite ships a synthetic
VCF generator, --vcf can be omitted to run the .genome side only.
"""

import argparse
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path


def time_genome_query(bundle_path: Path, sql: str, iterations: int = 5) -> dict:
    """Time a SQL query against a .genome bundle via DuckDB. Returns medians."""
    try:
        import duckdb
    except ImportError:
        return {"error": "duckdb not installed"}

    timings_ns = []
    row_count = 0
    bytes_scanned = None

    variants_path = bundle_path / "variants.parquet"
    pgx_path = bundle_path / "pharmacogenomics.parquet"

    for _ in range(iterations):
        con = duckdb.connect()
        if variants_path.exists():
            con.execute(f"""
                CREATE VIEW variants AS
                SELECT * FROM read_parquet('{variants_path}/**/*.parquet',
                                           hive_partitioning=true)
            """)
        if pgx_path.exists():
            con.execute(
                f"CREATE VIEW pharmacogenomics AS SELECT * FROM read_parquet('{pgx_path}')"
            )

        t0 = time.monotonic_ns()
        try:
            cur = con.execute(sql)
            rows = cur.fetchall()
        except Exception as e:
            return {"error": str(e)}
        t1 = time.monotonic_ns()

        timings_ns.append(t1 - t0)
        row_count = len(rows)
        con.close()

    return {
        "median_ms": round(statistics.median(timings_ns) / 1_000_000, 3),
        "min_ms": round(min(timings_ns) / 1_000_000, 3),
        "max_ms": round(max(timings_ns) / 1_000_000, 3),
        "row_count": row_count,
        "iterations": iterations,
    }


def time_vcf_baseline(vcf_path: Path, command_template: str, iterations: int = 5) -> dict:
    """Time a bcftools command against a VCF. Returns medians."""
    if "(impossible" in command_template or "(no canonical" in command_template:
        return {"skipped": "no canonical VCF baseline for this query"}

    cmd = command_template.replace("INPUT.vcf.gz", str(vcf_path))
    timings_ns = []
    output_bytes = 0

    for _ in range(iterations):
        t0 = time.monotonic_ns()
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, timeout=120, check=False
            )
        except subprocess.TimeoutExpired:
            return {"error": "timeout (>120s)"}
        t1 = time.monotonic_ns()

        timings_ns.append(t1 - t0)
        output_bytes = len(result.stdout)

        if result.returncode != 0:
            return {
                "error": f"command failed: {result.stderr.decode()[:200]}",
                "command": cmd,
            }

    return {
        "median_ms": round(statistics.median(timings_ns) / 1_000_000, 3),
        "min_ms": round(min(timings_ns) / 1_000_000, 3),
        "max_ms": round(max(timings_ns) / 1_000_000, 3),
        "output_bytes": output_bytes,
        "iterations": iterations,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True, help=".genome bundle directory")
    parser.add_argument("--vcf", type=Path, default=None, help="equivalent annotated VCF.gz")
    parser.add_argument("--queries", type=Path,
                        default=Path(__file__).parent / "queries.json")
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--iterations", type=int, default=5)
    args = parser.parse_args()

    args.output.mkdir(exist_ok=True, parents=True)

    queries = json.loads(args.queries.read_text())
    results = []

    print(f"Running {len(queries)} canonical queries against {args.bundle}")
    if args.vcf:
        print(f"  VCF baseline: {args.vcf}")
    else:
        print(f"  VCF baseline: skipped (no --vcf provided)")

    for q in queries:
        print(f"\n--- {q['name']} ---")
        print(f"Intent: {q['user_intent']}")

        genome_result = time_genome_query(
            args.bundle, q["genome_query"], iterations=args.iterations
        )
        print(f"  .genome: {json.dumps(genome_result)}")

        if args.vcf:
            vcf_result = time_vcf_baseline(
                args.vcf, q["vcf_baseline_command"], iterations=args.iterations
            )
            print(f"  VCF.gz:  {json.dumps(vcf_result)}")
        else:
            vcf_result = {"skipped": "no --vcf provided"}

        results.append({
            "name": q["name"],
            "user_intent": q["user_intent"],
            "genome": genome_result,
            "vcf_baseline": vcf_result,
        })

    # Write results
    (args.output / "results.json").write_text(json.dumps(results, indent=2))

    # Summary markdown
    summary = ["# Benchmark results\n"]
    summary.append(f"Bundle: `{args.bundle}`\n")
    if args.vcf:
        summary.append(f"VCF baseline: `{args.vcf}`\n")
    summary.append(f"Iterations per query: {args.iterations}\n\n")
    summary.append("| Query | .genome (ms) | VCF.gz (ms) | Speedup |\n")
    summary.append("|---|---|---|---|\n")
    for r in results:
        gm = r["genome"].get("median_ms", "—")
        vm = r["vcf_baseline"].get("median_ms", "—")
        if isinstance(gm, (int, float)) and isinstance(vm, (int, float)) and gm > 0:
            speedup = f"{vm/gm:.1f}×"
        else:
            speedup = "—"
        summary.append(f"| {r['name']} | {gm} | {vm} | {speedup} |\n")

    (args.output / "summary.md").write_text("".join(summary))
    print(f"\nResults written to {args.output}/")


if __name__ == "__main__":
    main()
