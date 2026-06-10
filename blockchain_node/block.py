import hashlib
import json
import time


class Block:
    def __init__(
        self,
        index,
        previous_hash,
        transactions,
        nonce,
        shard_id,
        miner_id,
        timestamp=None,
        block_hash=None,
    ):
        self.index = index
        self.previous_hash = previous_hash
        self.timestamp = timestamp if timestamp is not None else time.time()
        self.transactions = transactions
        self.nonce = nonce
        self.shard_id = shard_id
        self.miner_id = miner_id
        self.hash = block_hash or self.compute_hash()

    def compute_hash(self):
        payload = {
            "index": self.index,
            "previous_hash": self.previous_hash,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "nonce": self.nonce,
            "shard_id": self.shard_id,
            "miner_id": self.miner_id,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def to_dict(self):
        return {
            "index": self.index,
            "previous_hash": self.previous_hash,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "nonce": self.nonce,
            "shard_id": self.shard_id,
            "miner_id": self.miner_id,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            index=data["index"],
            previous_hash=data["previous_hash"],
            timestamp=data["timestamp"],
            transactions=data["transactions"],
            nonce=data["nonce"],
            shard_id=data["shard_id"],
            miner_id=data["miner_id"],
            block_hash=data["hash"],
        )
