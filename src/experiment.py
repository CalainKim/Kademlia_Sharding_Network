import random
import csv
import os

from src.lookup import KademliaLookup
from src.metrics import MetricRow
from src.network import Network


class ExperimentRunner:
    def __init__(self, id_bits=16, k=8, alpha=3, random_seed=42):
        self.id_bits = id_bits
        self.k = k
        self.alpha = alpha
        self.random_seed = random_seed

    def run_node_count_experiment(self, node_counts, shard_count, query_count):
        rows = []
        for node_count in node_counts:
            random.seed(self.random_seed + node_count)
            network = Network(id_bits=self.id_bits, k=self.k, shard_count=shard_count)
            network.create_nodes(node_count)
            network.bootstrap_routing_tables()
            network.register_shard_records()

            lookup = KademliaLookup(network, alpha=self.alpha, k=self.k)
            rows.append(self._run_method("broadcast", network, lookup, node_count, shard_count, query_count))
            rows.append(self._run_method("kademlia", network, lookup, node_count, shard_count, query_count))
        return rows

    def _run_method(self, method, network, lookup, node_count, shard_count, query_count):
        messages = []
        hops = []
        successes = 0
        visited_counts = []

        for _ in range(query_count):
            start_node = network.random_node()
            target_shard = random.randrange(shard_count)

            if method == "broadcast":
                result = lookup.broadcast_lookup_shard(start_node, target_shard)
            else:
                result = lookup.lookup_shard(start_node, target_shard)

            messages.append(result.messages)
            hops.append(result.hops)
            visited_counts.append(result.visited_count)
            successes += int(result.success)

        return MetricRow(
            method=method,
            node_count=node_count,
            shard_count=shard_count,
            query_count=query_count,
            average_messages=sum(messages) / len(messages),
            average_hops=sum(hops) / len(hops),
            success_rate=successes / query_count,
            average_visited_nodes=sum(visited_counts) / len(visited_counts),
        )

    def save_results(self, rows, output_path):
        with open(output_path, "w", newline="", encoding="utf-8") as csv_file:
            fieldnames = list(rows[0].__dict__.keys())
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row.__dict__)

    def save_report(self, rows, output_path):
        comparisons = self._comparison_rows(rows)
        with open(output_path, "w", encoding="utf-8") as report_file:
            report_file.write("# Experiment Report\n\n")
            report_file.write("## Summary\n\n")
            report_file.write(
                "This experiment compares broadcast-based shard lookup with "
                "Kademlia DHT-based shard lookup under the same network settings.\n\n"
            )
            report_file.write(
                "The key metric is message reduction: how many lookup messages "
                "Kademlia saves compared with broadcast.\n\n"
            )
            report_file.write("## Message Cost Comparison\n\n")
            report_file.write(
                "| Node Count | Broadcast Messages | Kademlia Messages | "
                "Reduction | Kademlia Hops | Success Rate |\n"
            )
            report_file.write(
                "| ---: | ---: | ---: | ---: | ---: | ---: |\n"
            )

            for row in comparisons:
                report_file.write(
                    f"| {row['node_count']} "
                    f"| {row['broadcast_messages']:.2f} "
                    f"| {row['kademlia_messages']:.2f} "
                    f"| {row['reduction']:.2f}% "
                    f"| {row['kademlia_hops']:.2f} "
                    f"| {row['kademlia_success_rate']:.2f} |\n"
                )

            best = max(comparisons, key=lambda row: row["node_count"])
            report_file.write("\n## Presentation Takeaway\n\n")
            report_file.write(
                f"When the network has {best['node_count']} nodes, broadcast "
                f"requires about {best['broadcast_messages']:.2f} messages, while "
                f"Kademlia requires about {best['kademlia_messages']:.2f} messages. "
                f"This is a {best['reduction']:.2f}% reduction in lookup traffic.\n\n"
            )
            report_file.write("## How To Reproduce\n\n")
            report_file.write("```bash\npython3 main.py\n```\n\n")
            report_file.write("Interactive large-scale simulation:\n\n")
            report_file.write("```bash\npython3 interactive/compare_server.py\n```\n\n")
            report_file.write("Localhost blockchain node demo:\n\n")
            report_file.write(
                "```bash\npython3 blockchain_node/run_nodes.py --nodes 8 --shards 2\n```\n"
            )

    def plot_messages(self, rows, output_path):
        plt = self._load_matplotlib()
        if plt is None:
            return False

        plt.figure(figsize=(8, 5))
        for method, group in self._group_by_method(rows).items():
            group.sort(key=lambda row: row.node_count)
            plt.plot(
                [row.node_count for row in group],
                [row.average_messages for row in group],
                marker="o",
                label=method,
            )
        plt.xlabel("Node count")
        plt.ylabel("Average messages")
        plt.title("Broadcast vs Kademlia message cost")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return True

    def plot_success_rate(self, rows, output_path):
        plt = self._load_matplotlib()
        if plt is None:
            return False

        plt.figure(figsize=(8, 5))
        for method, group in self._group_by_method(rows).items():
            group.sort(key=lambda row: row.node_count)
            plt.plot(
                [row.node_count for row in group],
                [row.success_rate for row in group],
                marker="o",
                label=method,
            )
        plt.xlabel("Node count")
        plt.ylabel("Success rate")
        plt.ylim(0, 1.05)
        plt.title("Lookup success rate")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
        return True

    def _group_by_method(self, rows):
        grouped = {}
        for row in rows:
            grouped.setdefault(row.method, []).append(row)
        return grouped

    def _comparison_rows(self, rows):
        by_key = {}
        for row in rows:
            key = (row.node_count, row.shard_count, row.query_count)
            by_key.setdefault(key, {})[row.method] = row

        comparisons = []
        for key, methods in sorted(by_key.items()):
            if "broadcast" not in methods or "kademlia" not in methods:
                continue
            broadcast = methods["broadcast"]
            kademlia = methods["kademlia"]
            reduction = 0.0
            if broadcast.average_messages > 0:
                reduction = (
                    (broadcast.average_messages - kademlia.average_messages)
                    / broadcast.average_messages
                    * 100
                )
            comparisons.append(
                {
                    "node_count": key[0],
                    "shard_count": key[1],
                    "query_count": key[2],
                    "broadcast_messages": broadcast.average_messages,
                    "kademlia_messages": kademlia.average_messages,
                    "reduction": reduction,
                    "kademlia_hops": kademlia.average_hops,
                    "kademlia_success_rate": kademlia.success_rate,
                }
            )
        return comparisons

    def _load_matplotlib(self):
        os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/matplotlib-cache")
        os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)
        try:
            import matplotlib.pyplot as plt
        except ModuleNotFoundError:
            return None
        return plt
