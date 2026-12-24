import random

from src.lookup import KademliaLookup
from src.network import Network


def build_network():
    random.seed(7)
    network = Network(id_bits=16, k=8, shard_count=8)
    network.create_nodes(300)
    network.bootstrap_routing_tables()
    network.register_shard_records()
    return network


def record_holders(network, shard_id):
    return [node for node in network.nodes.values() if node.get_shard_providers(shard_id)]


def test_offline_record_holders_cannot_answer():
    network = build_network()
    lookup = KademliaLookup(network, alpha=3, k=8)
    holders = record_holders(network, 0)
    holder_ids = {node.node_id for node in holders}
    start_node = next(
        node for node in network.nodes.values() if node.node_id not in holder_ids
    )

    # 기록을 가진 노드만 모두 끈다. 샤드를 가진 노드는 켜져 있어도 위치를 알 길이 없다.
    for node in holders:
        node.online = False
    assert any(
        provider.online for node in holders for provider in node.get_shard_providers(0)
    )

    assert lookup.lookup_shard(start_node, 0).success is False


def test_one_online_record_holder_is_enough():
    network = build_network()
    lookup = KademliaLookup(network, alpha=3, k=8)
    holders = record_holders(network, 0)
    target_id = network.shard_manager.shard_key(0)
    holders.sort(key=lambda node: node.node_id ^ target_id)
    holder_ids = {node.node_id for node in holders}
    start_node = next(
        node for node in network.nodes.values() if node.node_id not in holder_ids
    )

    for node in holders[1:]:
        node.online = False

    assert lookup.lookup_shard(start_node, 0).success is True
