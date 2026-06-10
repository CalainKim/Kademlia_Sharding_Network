from blockchain_node.block import Block


class Blockchain:
    def __init__(self, shard_id, node_id, difficulty=3):
        self.shard_id = shard_id
        self.node_id = node_id
        self.difficulty = difficulty
        self.chain = [self._create_genesis_block()]
        self.pending_transactions = []

    def _create_genesis_block(self):
        return Block(
            index=0,
            previous_hash="0",
            transactions=[{"type": "genesis", "shard_id": self.shard_id}],
            nonce=0,
            shard_id=self.shard_id,
            miner_id=0,
            timestamp=0,
        )

    @property
    def latest_block(self):
        return self.chain[-1]

    def add_transaction(self, transaction):
        self.pending_transactions.append(transaction)

    def mine_pending_transactions(self):
        transactions = list(self.pending_transactions)
        transactions.append(
            {
                "type": "reward",
                "miner_id": self.node_id,
                "shard_id": self.shard_id,
            }
        )

        block = Block(
            index=len(self.chain),
            previous_hash=self.latest_block.hash,
            transactions=transactions,
            nonce=0,
            shard_id=self.shard_id,
            miner_id=self.node_id,
        )
        self._proof_of_work(block)
        self.chain.append(block)
        self.pending_transactions.clear()
        return block

    def _proof_of_work(self, block):
        prefix = "0" * self.difficulty
        while not block.hash.startswith(prefix):
            block.nonce += 1
            block.hash = block.compute_hash()

    def add_block(self, block):
        if block.shard_id != self.shard_id:
            return False, "block belongs to a different shard"
        if block.index != len(self.chain):
            return False, "block index is not the next index"
        if block.previous_hash != self.latest_block.hash:
            return False, "previous hash does not match"
        if block.hash != block.compute_hash():
            return False, "block hash is invalid"
        if not block.hash.startswith("0" * self.difficulty):
            return False, "proof of work is invalid"

        self.chain.append(block)
        return True, "accepted"

    def to_list(self):
        return [block.to_dict() for block in self.chain]
