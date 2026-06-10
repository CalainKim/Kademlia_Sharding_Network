import random

from src.lookup import KademliaLookup
from src.network import Network


def test_kademlia_lookup_returns_closest_nodes():
    random.seed(7)
    network = Network(id_bits=8, k=4, shard_count=4)
    network.create_nodes(50)
    network.bootstrap_routing_tables()
    lookup = KademliaLookup(network, alpha=3, k=4)

    start_node = network.random_node()
    target_id = network.shard_manager.shard_key(1)
    result = lookup.lookup_node(start_node, target_id)

    assert result.success is True
    assert result.messages > 0
    assert len(result.closest_nodes) <= 4

