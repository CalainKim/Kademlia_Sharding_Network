from src.utils import hash_to_id


class ShardManager:
    def __init__(self, shard_count, id_bits=16):
        self.shard_count = shard_count
        self.id_bits = id_bits

    def assign_shard(self, node_id):
        return hash_to_id(f"node:{node_id}", self.id_bits) % self.shard_count

    def shard_key(self, shard_id):
        return hash_to_id(f"shard:{shard_id}", self.id_bits)

