import argparse

from config import (
    DEFAULT_ALPHA,
    DEFAULT_K,
    DEFAULT_QUERY_COUNT,
    DEFAULT_SHARD_COUNT,
    ID_BITS,
    RANDOM_SEED,
)
from src.experiment import ExperimentRunner


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--plots",
        action="store_true",
        help="generate matplotlib figures in results/figures",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    runner = ExperimentRunner(
        id_bits=ID_BITS,
        k=DEFAULT_K,
        alpha=DEFAULT_ALPHA,
        random_seed=RANDOM_SEED,
    )
    node_counts = [100, 300, 500, 1000]
    results = runner.run_node_count_experiment(
        node_counts=node_counts,
        shard_count=DEFAULT_SHARD_COUNT,
        query_count=DEFAULT_QUERY_COUNT,
    )
    runner.save_results(results, "results/csv/experiment_results.csv")
    runner.save_report(results, "results/report.md")

    print("Experiment complete.")
    print("CSV: results/csv/experiment_results.csv")
    print("Report: results/report.md")

    if args.plots:
        messages_plot_created = runner.plot_messages(
            results,
            "results/figures/messages_by_node_count.png",
        )
        success_plot_created = runner.plot_success_rate(
            results,
            "results/figures/success_rate_by_node_count.png",
        )
        if messages_plot_created and success_plot_created:
            print("Figures:")
            print("- results/figures/messages_by_node_count.png")
            print("- results/figures/success_rate_by_node_count.png")
        else:
            print("matplotlib is not installed, so figure generation was skipped.")
            print("Install dependencies with: pip install -r requirements.txt")
    else:
        print("Figures skipped. Use --plots to generate matplotlib figures.")


if __name__ == "__main__":
    main()
