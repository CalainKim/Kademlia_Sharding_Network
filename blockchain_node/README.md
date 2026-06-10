# Localhost Blockchain Network Mode

이 모드는 한 컴퓨터에서 여러 블록체인 노드를 실제 HTTP 서버 프로세스로 실행합니다.

예를 들어 노드 8개를 실행하면 다음처럼 서로 다른 포트가 사용됩니다.

```text
Node 1 -> 127.0.0.1:5001
Node 2 -> 127.0.0.1:5002
...
```

## 실행

```bash
python3 blockchain_node/run_nodes.py --nodes 8 --shards 2
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8100
```

## 기능

- 각 노드는 독립적인 HTTP 서버 프로세스입니다.
- 각 노드는 shard ID와 간단한 blockchain을 가집니다.
- `Mine block` 버튼으로 블록을 생성하고 같은 shard peer에게 전파합니다.
- `Compare discovery` 버튼으로 broadcast shard discovery와 Kademlia shard discovery를 비교합니다.

## 주의

대규모 노드 실험은 `interactive/compare_server.py`의 in-memory simulation을 사용하세요.
이 모드는 실제 localhost 서버 통신을 보여주기 위한 소규모 데모용입니다.
