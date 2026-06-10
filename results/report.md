# Experiment Report

## Summary

This experiment compares broadcast-based shard lookup with Kademlia DHT-based shard lookup under the same network settings.

The key metric is message reduction: how many lookup messages Kademlia saves compared with broadcast.

## Message Cost Comparison

| Node Count | Broadcast Messages | Kademlia Messages | Reduction | Kademlia Hops | Success Rate |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 99.00 | 9.02 | 90.89% | 3.33 | 1.00 |
| 300 | 299.00 | 10.17 | 96.60% | 3.81 | 1.00 |
| 500 | 499.00 | 10.89 | 97.82% | 4.11 | 1.00 |
| 1000 | 999.00 | 12.23 | 98.78% | 4.87 | 1.00 |

## Presentation Takeaway

When the network has 1000 nodes, broadcast requires about 999.00 messages, while Kademlia requires about 12.23 messages. This is a 98.78% reduction in lookup traffic.

## How To Reproduce

```bash
python3 main.py
```

Interactive large-scale simulation:

```bash
python3 interactive/compare_server.py
```

Localhost blockchain node demo:

```bash
python3 blockchain_node/run_nodes.py --nodes 8 --shards 2
```
