import random
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.kbucket import KBucket
from src.lookup import KademliaLookup
from src.network import Network
from src.node import Node
from src.shard import ShardManager
from src.utils import bucket_index, xor_distance


def test_distance():
    assert xor_distance(0b101100, 0b101000) == 0b000100
    assert bucket_index(0b0000, 0b0001, 4) == 0
    assert bucket_index(0b0000, 0b1000, 4) == 3


def test_kbucket():
    bucket = KBucket(1, 16, k=2)
    assert bucket.add_node(Node(1, 0)) is True
    assert bucket.add_node(Node(2, 0)) is True
    assert bucket.add_node(Node(3, 0)) is False
    assert len(bucket.get_nodes()) == 2


def test_shard_manager():
    manager = ShardManager(shard_count=8, id_bits=16)
    for node_id in range(100):
        assert 0 <= manager.assign_shard(node_id) < 8
    assert 0 <= manager.shard_key(3) < 2**16


def test_lookup():
    random.seed(7)
    network = Network(id_bits=8, k=4, shard_count=4)
    network.create_nodes(50)
    network.bootstrap_routing_tables()
    network.register_shard_records()

    lookup = KademliaLookup(network, alpha=3, k=4)
    result = lookup.lookup_shard(network.random_node(), shard_id=1)

    assert result.success is True
    assert result.messages > 0


if __name__ == "__main__":
    test_distance()
    test_kbucket()
    test_shard_manager()
    test_lookup()
    print("Smoke tests passed.")
