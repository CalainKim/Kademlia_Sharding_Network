import argparse
import csv
import random
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.lookup import KademliaLookup
from src.network import Network


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--nodes", type=int, default=1000)
    parser.add_argument("--shards", type=int, default=8)
    parser.add_argument("--queries", type=int, default=100)
    parser.add_argument("--id-bits", type=int, default=16)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--alpha", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        default="results/csv/churn_results.csv",
    )
    return parser.parse_args()


def run_churn_experiment(args):
    random.seed(args.seed)
    network = Network(id_bits=args.id_bits, k=args.k, shard_count=args.shards)
    network.create_nodes(args.nodes)
    network.bootstrap_routing_tables()
    network.register_shard_records()
    lookup = KademliaLookup(network, alpha=args.alpha, k=args.k)

    rows = []
    for churn_rate in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
        successes = 0
        messages = []
        hops = []
        latencies = []

        for _ in range(args.queries):
            network.reset_churn()
            start_node = network.random_online_node()
            target_shard = random.randrange(args.shards)
            offline_nodes = network.apply_churn(
                churn_rate,
                protected_node_ids={start_node.node_id},
            )

            started_at = time.perf_counter()
            result = lookup.lookup_shard(start_node, target_shard)
            latency_ms = (time.perf_counter() - started_at) * 1000

            successes += int(result.success)
            messages.append(result.messages)
            hops.append(result.hops)
            latencies.append(latency_ms)

        rows.append(
            {
                "churn_rate": churn_rate,
                "node_count": args.nodes,
                "shard_count": args.shards,
                "query_count": args.queries,
                "success_rate": successes / args.queries,
                "average_messages": sum(messages) / len(messages),
                "average_hops": sum(hops) / len(hops),
                "average_latency_ms": sum(latencies) / len(latencies),
                "offline_nodes": int(args.nodes * churn_rate),
            }
        )

    return rows


def save_rows(rows, output_path):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    args = parse_args()
    rows = run_churn_experiment(args)
    save_rows(rows, args.output)
    print(f"Churn experiment complete: {args.output}")
    for row in rows:
        print(
            f"churn={row['churn_rate']:.0%}, "
            f"success={row['success_rate']:.2f}, "
            f"messages={row['average_messages']:.2f}, "
            f"latency={row['average_latency_ms']:.3f}ms"
        )


if __name__ == "__main__":
    main()
