# Interactive Comparison

이 폴더는 실행 시 입력한 조건에 따라 broadcast lookup과 Kademlia lookup을 즉시 비교합니다.

## 대화형 실행

```bash
python3 interactive/compare_cli.py
```

실행 후 노드 수, 샤드 수, target shard를 입력하면 됩니다.

## 명령어 인자 실행

```bash
python3 interactive/compare_cli.py --nodes 1000 --shards 8 --target-shard 3
```

예시 출력:

```text
Broadcast lookup
- messages      : 999

Kademlia lookup
- messages      : 12

Message reduction: 98.80%
```

이 비교는 미리 저장된 값이 아니라, 입력 조건으로 새 네트워크를 생성한 뒤 실제 lookup을 수행해서 계산됩니다.

## 브라우저 시각화

```bash
python3 interactive/compare_server.py
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:8000
```

화면에서 노드 수, 샤드 수, target shard, `k`, `alpha`를 바꾸고 `Run`을 누르면 broadcast와 Kademlia 결과가 새로 계산됩니다.
