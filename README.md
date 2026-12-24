<div align="center">

<img src="docs/readme/kademlia-hero.gif" alt="Kademlia 샤딩 시뮬레이터 소개 영상" width="100%">

# Kademlia 샤딩 시뮬레이터

블록체인 샤딩 네트워크에서 샤드와 노드를 Kademlia DHT 로 찾는 시뮬레이터다.<br/>
모두에게 묻는 broadcast 대신 XOR 거리로 좁혀 가며 찾아, 노드 1,000개에서 탐색 메시지를 98.8% 줄였다.

**개인 토이 프로젝트, 2026.06** &nbsp;|&nbsp; Built with [Python](https://www.python.org/), [Docker](https://www.docker.com/), [matplotlib](https://matplotlib.org/)

[![Toy project](https://img.shields.io/badge/Toy%20project-%EA%B0%9C%EC%9D%B8-6c5ce7)](#개요)
[![Period](https://img.shields.io/badge/%EA%B8%B0%EA%B0%84-2026.06-0984e3)](#개요)
[![Messages](https://img.shields.io/badge/%EB%A9%94%EC%8B%9C%EC%A7%80-98.8%25%20%EA%B0%90%EC%86%8C-00b894)](#결과)

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![matplotlib](https://img.shields.io/badge/matplotlib-11557C)](https://matplotlib.org/)

**[개요](#개요)** &nbsp;|&nbsp; **[결과](#결과)** &nbsp;|&nbsp; **[시작하기](#시작하기)** &nbsp;|&nbsp; **[구조](#구조)**

</div>

## 개요

샤딩된 블록체인에서는 원하는 샤드를 가진 노드를 먼저 찾아야 한다. broadcast 는 노드 수 N 에 비례해 매번 N-1개 메시지를 보낸다. 이 프로젝트는 샤드 키에 XOR 거리로 가까운 노드에 제공자 기록을 두고 반복 탐색해 이 비용을 얼마나 줄일 수 있는지 같은 조건에서 비교한다. 실제 암호화폐 구현이 목표가 아니라 네트워크 구조, 라우팅 테이블, XOR 거리, 샤드 탐색 효율을 비교하는 것이 목표다.

- **Kademlia 직접 구현.** XOR 거리, k-bucket 라우팅 테이블, alpha 병렬 질의를 쓰는 반복 노드 탐색을 [`src/`](src/) 에 직접 만들었다.
- **broadcast 와 같은 조건 비교.** 샤드 배정, 샤드 제공자 기록 등록, broadcast 기준선을 두고 메시지 수, hop 수, 성공률을 재서 CSV 와 그래프로 남긴다.
- **실제 HTTP 노드 데모.** [`blockchain_node/`](blockchain_node/) 는 노드마다 HTTP 서버 프로세스를 띄워 블록 생성, 같은 샤드 피어로 블록 전파, 두 방식의 샤드 탐색을 보여 준다.
- **Docker 10노드 클러스터.** [`docker-compose.yml`](docker-compose.yml) 로 격리된 노드 10개와 부트스트랩을 함께 띄운다.
- **노드 이탈과 입력값 비교.** 일부 노드를 offline 으로 바꾸는 churn 실험과, 노드 수와 샤드 수를 직접 넣어 보는 CLI 와 브라우저 화면이 있다.

## 동작 방식

### 반복 노드 탐색

후보 목록을 XOR 거리로 정렬해 아직 묻지 않은 alpha(3)개에 `FIND_NODE` 를 보낸다. 받은 노드를 합쳐 가까운 k(8)개만 남기고, 더 가까워지지 않으면서 물을 노드가 없으면 멈춘다 ([`src/lookup.py`](src/lookup.py)).

### 샤드 키와 제공자 기록

샤드 키는 `SHA-1("shard:<id>")` 를 16비트로 줄인 값이다. 그 키에 가장 가까운 k개 노드에 해당 샤드의 노드 목록을 저장하고, 탐색 끝에서 온라인 제공자를 꺼낸다 ([`src/shard.py`](src/shard.py), [`src/network.py`](src/network.py)).

```text
샤드 ID -> SHA-1("shard:<id>") 16비트 키
        -> 키에 가까운 k개 노드에 제공자 기록 저장
질의 노드 -> alpha개에 FIND_NODE -> 더 가까운 노드 -> ... -> 제공자 기록 도달
```

### broadcast 기준선

자기 자신을 뺀 모든 노드에 한 라운드로 메시지를 보낸다. 그래서 메시지 수는 항상 N-1 이다.

### 재현 가능한 설정

ID 16비트, `k=8`, `alpha=3`, 시드 42를 [`config.py`](config.py) 에 고정했다. 노드 수마다 시드를 42+N 으로 두어 다시 돌려도 같은 값이 나온다. 대규모 실험은 메모리 안 시뮬레이션으로, 실제 서버 통신은 소규모 데모로 나눴다.

## 결과

메모리 안 시뮬레이션, 샤드 8개, 질의 100회 평균이다. Kademlia 메시지는 `FIND_NODE` 호출 수다 ([`results/report.md`](results/report.md)).

| 노드 수 | broadcast 메시지 | Kademlia 메시지 | 감소율 | Kademlia hop | 성공률 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 99 | 9.02 | 90.89% | 3.33 | 100% |
| 300 | 299 | 10.17 | 96.60% | 3.81 | 100% |
| 500 | 499 | 10.89 | 97.82% | 4.11 | 100% |
| 1,000 | 999 | 12.23 | 98.78% | 4.87 | 100% |

<p align="center">
  <img src="results/figures/messages_by_node_count.png" alt="노드 수별 평균 메시지 수" width="48%">
  <img src="results/figures/success_rate_by_node_count.png" alt="노드 수별 탐색 성공률" width="48%">
</p>

broadcast 는 노드 수에 비례해 늘고, Kademlia 는 노드가 10배 늘어도 메시지가 9.02에서 12.23으로만 늘었다.

노드 이탈 실험은 노드 1,000개, 샤드 8개, 이탈률마다 질의 3,000회에서 시작 노드를 이탈에서 보호하고 돌렸다 ([`results/csv/churn_results.csv`](results/csv/churn_results.csv)).

| 이탈률 | 오프라인 노드 | 평균 메시지 | 성공률 |
| ---: | ---: | ---: | ---: |
| 0% | 0 | 11.39 | 100.0% |
| 10% | 100 | 11.10 | 100.0% |
| 20% | 200 | 11.13 | 100.0% |
| 30% | 300 | 11.28 | 100.0% |
| 40% | 400 | 11.48 | 99.8% |
| 50% | 500 | 11.87 | 98.3% |
| 60% | 600 | 12.44 | 94.0% |

같은 제공자 기록을 가까운 노드 8개가 함께 갖고 있어 40%가 꺼져도 거의 다 찾는다. 꺼진 노드에 저장된 기록은 읽지 않는다. 처음 코드는 이 기록까지 읽어 성공률을 높게 셌고, 지금 값은 이를 고쳐 다시 잰 것이다.

## 시작하기

### 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 기본 실험

```bash
# 실험 실행
python3 main.py

# 그래프까지 생성
python3 main.py --plots
```

실행 후 결과는 다음 위치에 저장된다.

```text
results/csv/experiment_results.csv
results/report.md
results/figures/messages_by_node_count.png
results/figures/success_rate_by_node_count.png
```

### 입력값으로 비교 실행

노드 수와 샤드 수를 직접 넣어 broadcast 와 Kademlia 탐색을 비교한다. 자세한 내용은 [`interactive/README.md`](interactive/README.md) 에 있다.

```bash
# 대화형으로 입력
python3 interactive/compare_cli.py

# 인자로 입력
python3 interactive/compare_cli.py --nodes 1000 --shards 8 --target-shard 3

# 브라우저에서 그림으로 비교 (http://127.0.0.1:8000)
python3 interactive/compare_server.py
```

### localhost 블록체인 노드

여러 노드를 실제 HTTP 서버 프로세스로 실행한다. 블록 생성, 같은 샤드 피어로 블록 전파, broadcast 와 Kademlia 샤드 탐색 비교를 볼 수 있다. 자세한 내용은 [`blockchain_node/README.md`](blockchain_node/README.md) 에 있다.

```bash
# 대시보드: http://127.0.0.1:8100
python3 blockchain_node/run_nodes.py --nodes 8 --shards 2
```

노드 사이 요청은 다음과 같다 ([`blockchain_node/node_server.py`](blockchain_node/node_server.py)).

| 요청 | 역할 |
| --- | --- |
| `GET /status`, `/chain`, `/peers` | 노드 상태, 블록체인, 피어 목록 |
| `POST /peers` | 부트스트랩이 피어 목록을 넣음 |
| `POST /transaction`, `/mine`, `/block` | 거래 추가, 작업증명 블록 생성과 전파, 받은 블록 검증 |
| `POST /find_node` | XOR 거리로 가까운 피어 k개를 돌려주는 `FIND_NODE` RPC |
| `POST /find_shard_broadcast`, `/find_shard_kademlia` | 두 방식으로 샤드를 찾아 메시지 수 비교 |

### churn 시뮬레이션

일부 노드를 offline 처리한 뒤 Kademlia 탐색 성공률과 latency 를 잰다. 결과는 `results/csv/churn_results.csv` 에 저장된다.

```bash
python3 experiments/churn_simulation.py --nodes 1000 --shards 8 --queries 3000
```

### Docker 10노드 클러스터

```bash
docker compose up --build

# 예시 endpoint
curl http://127.0.0.1:6101/status
curl http://127.0.0.1:6110/status
```

### 테스트

```bash
pytest

# pytest 가 없는 환경의 smoke test
python3 tests/run_smoke_tests.py
```

## 구조

| 디렉터리 | 역할 |
| --- | --- |
| [`src/`](src/) | XOR 거리, k-bucket, 라우팅 테이블, 반복 탐색, 샤드, 네트워크, 측정, 실험 로직 |
| [`experiments/`](experiments/) | 노드 이탈(churn) 실험 |
| [`interactive/`](interactive/) | 입력값 비교 CLI 와 브라우저 비교 화면 |
| [`blockchain_node/`](blockchain_node/) | 블록, 블록체인, HTTP 노드 서버, localhost 다중 노드 실행 |
| [`docker/`](docker/) | Docker 클러스터 부트스트랩 스크립트 |
| [`results/`](results/) | 실험 CSV, 보고서, 그래프 |
| [`tests/`](tests/) | 거리, k-bucket, 탐색, 샤드 테스트와 smoke test |
| [`docs/readme/`](docs/readme/) | README 소개 영상 |

설정값은 [`config.py`](config.py), 실행 진입점은 [`main.py`](main.py) 다.

## 실험 아이디어

- 노드 수가 늘 때 broadcast 와 Kademlia 의 평균 메시지 수 비교
- 샤드 수가 늘 때 탐색 성공률 비교
- k-bucket 크기 `k` 변화 실험
- 병렬 질의 개수 `alpha` 변화 실험
- 노드 이탈 churn 추가 실험

## 문서

- [`results/report.md`](results/report.md) : 실험 결과 보고서
- [`interactive/README.md`](interactive/README.md) : 입력값 비교 도구 사용법
- [`blockchain_node/README.md`](blockchain_node/README.md) : localhost 블록체인 노드 모드 설명
