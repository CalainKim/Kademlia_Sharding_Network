# Docker Cluster Demo

This folder defines a 10-node containerized blockchain/DHT cluster.

## Run

```bash
docker compose up --build
```

Each node runs `blockchain_node/node_server.py` inside an isolated container.
The `bootstrap` service waits for the nodes and posts the peer list to each node.

## Example Node Endpoints

```text
http://127.0.0.1:6101/status
http://127.0.0.1:6102/status
...
http://127.0.0.1:6110/status
```

## Demo Requests

Mine a block on node1:

```bash
curl -X POST http://127.0.0.1:6101/mine
```

Run shard discovery from node1:

```bash
curl -X POST http://127.0.0.1:6101/find_shard_kademlia \
  -H 'Content-Type: application/json' \
  -d '{"target_shard": 1}'
```
