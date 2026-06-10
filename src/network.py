import random

from src.node import Node
from src.shard import ShardManager
from src.utils import random_node_id, xor_distance


class Network:
    def __init__(self, id_bits=16, k=8, shard_count=8):
        self.id_bits = id_bits
        self.k = k
        self.nodes = {}
        self.message_count = 0
        self.shard_manager = ShardManager(shard_count, id_bits=id_bits)

    def add_node(self, node):
        self.nodes[node.node_id] = node

    def create_nodes(self, node_count):
        while len(self.nodes) < node_count:
            node_id = random_node_id(self.id_bits)
            if node_id in self.nodes:
                continue
            shard_id = self.shard_manager.assign_shard(node_id)
            self.add_node(Node(node_id, shard_id, id_bits=self.id_bits, k=self.k))

    def bootstrap_routing_tables(self, contacts_per_node=None):
        node_list = list(self.nodes.values())
        if contacts_per_node is None:
            contacts_per_node = min(len(node_list) - 1, self.k * self.id_bits)

        for node in node_list:
            candidates = [candidate for candidate in node_list if candidate.node_id != node.node_id]
            sample_size = min(len(candidates), contacts_per_node)
            for contact in random.sample(candidates, sample_size):
                node.add_contact(contact)

    def register_shard_records(self, providers_per_shard=None, replica_count=None):
        if providers_per_shard is None:
            providers_per_shard = self.k
        if replica_count is None:
            replica_count = self.k

        node_list = list(self.nodes.values())
        for shard_id in range(self.shard_manager.shard_count):
            shard_key = self.shard_manager.shard_key(shard_id)
            providers = self.nodes_in_shard(shard_id)[:providers_per_shard]
            storage_nodes = sorted(
                node_list,
                key=lambda node: xor_distance(node.node_id, shard_key),
            )[:replica_count]

            for storage_node in storage_nodes:
                storage_node.store_shard_providers(shard_id, providers)

    def apply_churn(self, churn_rate, protected_node_ids=None):
        protected_node_ids = set(protected_node_ids or [])
        candidates = [
            node
            for node in self.nodes.values()
            if node.node_id not in protected_node_ids
        ]
        offline_count = int(len(candidates) * churn_rate)
        offline_nodes = random.sample(candidates, 
        min(offline_count, len(candidates)))

        for node in self.nodes.values():
            node.online = True
        for node in offline_nodes:
            node.online = False

        return offline_nodes

    def reset_churn(self):
        for node in self.nodes.values():
            node.online = True

    def reset_message_count(self):
        self.message_count = 0

    def send_find_node(self, from_node, to_node, target_id, count):
        self.message_count += 1
        if not to_node.online:
            return []
        from_node.add_contact(to_node)
        to_node.add_contact(from_node)
        return to_node.find_node(target_id, count)

    def nodes_in_shard(self, shard_id):
        return [
            node
            for node in self.nodes.values()
            if node.shard_id == shard_id and node.online
        ]

    def online_nodes(self):
        return [node for node in self.nodes.values() if node.online]

    def random_node(self):
        return random.choice(list(self.nodes.values()))

    def random_online_node(self):
        online_nodes = self.online_nodes()
        if not online_nodes:
            raise ValueError("no online nodes are available")
        return random.choice(online_nodes)
