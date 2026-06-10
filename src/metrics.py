from dataclasses import dataclass


@dataclass
class MetricRow:
    method: str
    node_count: int
    shard_count: int
    query_count: int
    average_messages: float
    average_hops: float
    success_rate: float
    average_visited_nodes: float

