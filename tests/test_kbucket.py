from src.kbucket import KBucket
from src.node import Node


def test_kbucket_add_node_limit():
    bucket = KBucket(1, 16, k=2)
    bucket.add_node(Node(1, 0))
    bucket.add_node(Node(2, 0))
    accepted = bucket.add_node(Node(3, 0))

    assert accepted is False
    assert len(bucket.get_nodes()) == 2


def test_kbucket_refresh_existing_node():
    bucket = KBucket(1, 16, k=2)
    node = Node(1, 0)
    bucket.add_node(node)
    bucket.add_node(node)

    assert len(bucket.get_nodes()) == 1

