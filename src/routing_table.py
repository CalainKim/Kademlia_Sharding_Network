from src.kbucket import KBucket
from src.utils import bucket_index, xor_distance


class RoutingTable:
    def __init__(self, owner_node, id_bits=16, k=8):
        self.owner = owner_node
        self.id_bits = id_bits
        self.k = k
        self.buckets = [
            KBucket(2**i, 2 ** (i + 1), k)
            for i in range(id_bits)
        ]

    def update(self, node):
        index = bucket_index(self.owner.node_id, node.node_id, self.id_bits)
        if index is None:
            return False
        return self.buckets[index].add_node(node)

    def all_contacts(self):
        contacts = []
        for bucket in self.buckets:
            contacts.extend(bucket.get_nodes())
        return contacts

    def find_closest(self, target_id, count):
        contacts = self.all_contacts()
        contacts.sort(key=lambda node: xor_distance(node.node_id, target_id))
        return contacts[:count]

    def size(self):
        return len(self.all_contacts())

