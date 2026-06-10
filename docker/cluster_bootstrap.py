import json
import os
import time
import urllib.request


def post_json(url, payload, timeout=3):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_json(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def load_peers():
    raw = os.environ["PEERS_JSON"]
    return json.loads(raw)


def wait_until_ready(peers, timeout=30):
    deadline = time.time() + timeout
    pending = {peer["node_id"]: peer for peer in peers}

    while pending and time.time() < deadline:
        for node_id, peer in list(pending.items()):
            try:
                get_json(f"http://{peer['host']}:{peer['port']}/status", timeout=1)
                pending.pop(node_id)
            except Exception:
                pass
        time.sleep(0.5)

    if pending:
        raise RuntimeError(f"nodes not ready: {sorted(pending)}")


def configure_peers(peers):
    for peer in peers:
        url = f"http://{peer['host']}:{peer['port']}/peers"
        result = post_json(url, {"peers": peers})
        print(f"configured node {peer['node_id']}: {result}")


def main():
    peers = load_peers()
    wait_until_ready(peers)
    configure_peers(peers)
    print("docker cluster bootstrap complete")


if __name__ == "__main__":
    main()
