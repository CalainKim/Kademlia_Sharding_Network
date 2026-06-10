import argparse
import random
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.lookup import KademliaLookup
from src.network import Network


def positive_int(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be positive")
    return parsed


def parse_args():
    parser = argparse.ArgumentParser(
        description="Compare broadcast lookup and Kademlia shard lookup.",
    )
    parser.add_argument("--nodes", type=positive_int, help="number of nodes")
    parser.add_argument("--shards", type=positive_int, help="number of shards")
    parser.add_argument("--target-shard", type=int, help="target shard id")
    parser.add_argument("--id-bits", type=positive_int, default=16, help="node ID bit length")
    parser.add_argument("--k", type=positive_int, default=8, help="k-bucket size")
    parser.add_argument("--alpha", type=positive_int, default=3, help="parallel lookup width")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    return parser.parse_args()


def prompt_int(label, default, minimum=1, maximum=None):
    while True:
        raw = input(f"{label} [{default}]: ").strip()
        value = default if raw == "" else int(raw)
        if value < minimum:
            print(f"Please enter a value >= {minimum}.")
            continue
        if maximum is not None and value > maximum:
            print(f"Please enter a value <= {maximum}.")
            continue
        return value


def fill_missing_args(args):
    needs_prompt = (
        args.nodes is None
        or args.shards is None
        or args.target_shard is None
    )
    if needs_prompt:
        print("Enter simulation settings. Press Enter to use the default value.")

    if args.nodes is None:
        args.nodes = prompt_int("Node count", 500, minimum=2)
    if args.shards is None:
        args.shards = prompt_int("Shard count", 8, minimum=1, maximum=args.nodes)
    if args.target_shard is None:
        args.target_shard = prompt_int(
            "Target shard",
            0,
            minimum=0,
            maximum=args.shards - 1,
        )
    return args


def validate_args(args):
    if args.shards > args.nodes:
        raise ValueError("shard count must be less than or equal to node count")
    if not 0 <= args.target_shard < args.shards:
        raise ValueError("target shard must be in range [0, shard_count - 1]")
    if args.id_bits < args.nodes.bit_length():
        raise ValueError("id_bits is too small for the requested node count")


def run_comparison(args):
    random.seed(args.seed)
    network = Network(id_bits=args.id_bits, k=args.k, shard_count=args.shards)
    network.create_nodes(args.nodes)
    network.bootstrap_routing_tables()
    network.register_shard_records()

    lookup = KademliaLookup(network, alpha=args.alpha, k=args.k)
    start_node = network.random_node()

    broadcast = lookup.broadcast_lookup_shard(start_node, args.target_shard)
    kademlia = lookup.lookup_shard(start_node, args.target_shard)

    reduction = 0.0
    if broadcast.messages > 0:
        reduction = (
            (broadcast.messages - kademlia.messages)
            / broadcast.messages
            * 100
        )

    return start_node, broadcast, kademlia, reduction


def print_result(args, start_node, broadcast, kademlia, reduction):
    print()
    print("=== Same Scenario Comparison ===")
    print(f"Node count   : {args.nodes}")
    print(f"Shard count  : {args.shards}")
    print(f"Target shard : {args.target_shard}")
    print(f"Start node   : {start_node.node_id} (shard {start_node.shard_id})")
    print()
    print("Broadcast lookup")
    print(f"- success       : {broadcast.success}")
    print(f"- messages      : {broadcast.messages}")
    print(f"- hops          : {broadcast.hops}")
    print(f"- visited nodes : {broadcast.visited_count}")
    print()
    print("Kademlia lookup")
    print(f"- success       : {kademlia.success}")
    print(f"- messages      : {kademlia.messages}")
    print(f"- hops          : {kademlia.hops}")
    print(f"- visited nodes : {kademlia.visited_count}")
    print()
    print(f"Message reduction: {reduction:.2f}%")


def main():
    args = fill_missing_args(parse_args())
    validate_args(args)
    start_node, broadcast, kademlia, reduction = run_comparison(args)
    print_result(args, start_node, broadcast, kademlia, reduction)


if __name__ == "__main__":
    main()
