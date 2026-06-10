from src.shard import ShardManager


def test_assign_shard_is_in_range():
    manager = ShardManager(shard_count=8, id_bits=16)

    for node_id in range(100):
        assert 0 <= manager.assign_shard(node_id) < 8


def test_shard_key_is_in_id_space():
    manager = ShardManager(shard_count=8, id_bits=16)
    assert 0 <= manager.shard_key(3) < 2**16
