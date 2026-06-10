# Kademlia DHT 기반 블록체인 샤딩 네트워크 시뮬레이터

이 프로젝트는 블록체인 샤딩 네트워크에서 broadcast 기반 탐색 비용을 줄이기 위해 Kademlia DHT 기반 shard/node lookup을 시뮬레이션합니다.

핵심 목표는 실제 암호화폐 구현이 아니라 네트워크 구조, 라우팅 테이블, XOR distance, shard lookup 효율을 비교하는 것입니다.

## 기능

- Kademlia XOR distance
- k-bucket routing table
- iterative node lookup
- shard assignment
- shard provider record registration
- shard lookup
- broadcast baseline
- 메시지 수, hop 수, 성공률 측정
- CSV 결과 저장
- 그래프 생성

## 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 실행

```bash
python3 main.py
```

그래프까지 생성하려면 다음처럼 실행합니다.

```bash
python3 main.py --plots
```

실행 후 결과는 다음 위치에 저장됩니다.

```text
results/csv/experiment_results.csv
results/report.md
results/figures/messages_by_node_count.png
results/figures/success_rate_by_node_count.png
```

## 입력값으로 비교 실행

노드 수와 샤드 수를 직접 입력해서 broadcast와 Kademlia lookup을 비교할 수 있습니다.

```bash
python3 interactive/compare_cli.py
```

또는 명령어 인자를 줄 수 있습니다.

```bash
python3 interactive/compare_cli.py --nodes 1000 --shards 8 --target-shard 3
```

브라우저에서 그림으로 비교하려면 다음을 실행합니다.

```bash
python3 interactive/compare_server.py
```

그 다음 `http://127.0.0.1:8000`을 엽니다.

## localhost 블록체인 노드 실행

여러 노드를 실제 HTTP 서버 프로세스로 실행하려면 다음을 사용합니다.

```bash
python3 blockchain_node/run_nodes.py --nodes 8 --shards 2
```

대시보드 주소:

```text
http://127.0.0.1:8100
```

이 모드에서는 블록 생성, 같은 shard peer로 block broadcast, broadcast/Kademlia shard discovery 비교를 볼 수 있습니다.

## churn 시뮬레이션

일부 노드를 offline 처리한 뒤 Kademlia lookup 성공률과 latency를 측정합니다.

```bash
python3 experiments/churn_simulation.py --nodes 1000 --shards 8 --queries 100
```

결과:

```text
results/csv/churn_results.csv
```

## Docker 10-node cluster

Docker 기반 격리 노드 클러스터를 실행합니다.

```bash
docker compose up --build
```

예시 endpoint:

```text
http://127.0.0.1:6101/status
http://127.0.0.1:6110/status
```

## 테스트

```bash
pytest
```

`pytest`를 설치하지 않은 환경에서는 다음 smoke test를 사용할 수 있습니다.

```bash
python3 tests/run_smoke_tests.py
```

## 프로젝트 구조

```text
.
├── config.py
├── main.py
├── requirements.txt
├── src/
│   ├── experiment.py
│   ├── kbucket.py
│   ├── lookup.py
│   ├── metrics.py
│   ├── network.py
│   ├── node.py
│   ├── routing_table.py
│   ├── shard.py
│   └── utils.py
├── tests/
└── results/
```

## 실험 아이디어

- 노드 수가 증가할 때 broadcast와 Kademlia의 평균 메시지 수 비교
- shard 수가 증가할 때 lookup 성공률 비교
- k-bucket 크기 `k` 변화 실험
- 병렬 질의 개수 `alpha` 변화 실험
- 노드 이탈 churn 추가 실험
