from src.routing_table import RoutingTable


class Node:
    def __init__(self, node_id, shard_id, id_bits=16, k=8):
        self.node_id = node_id
        self.shard_id = shard_id
        self.routing_table = RoutingTable(self, id_bits=id_bits, k=k)
        self.known_shards = {}
        self.online = True

    def add_contact(self, node):
        if node.node_id != self.node_id:
            self.routing_table.update(node)

    def find_node(self, target_id, count):
        return self.routing_table.find_closest(target_id, count)

    def store_shard_providers(self, shard_id, providers):
        self.known_shards[shard_id] = list(providers)

    def get_shard_providers(self, shard_id):
        return self.known_shards.get(shard_id, [])

    def __repr__(self):
        return f"Node(id={self.node_id}, shard={self.shard_id})"
