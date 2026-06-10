import argparse
import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from blockchain_node.block import Block
from blockchain_node.blockchain import Blockchain
from src.utils import hash_to_id, xor_distance


class NodeState:
    def __init__(self, node_id, shard_id, host, port, id_bits, k, alpha, difficulty):
        self.node_id = node_id
        self.shard_id = shard_id
        self.host = host
        self.port = port
        self.id_bits = id_bits
        self.k = k
        self.alpha = alpha
        self.blockchain = Blockchain(shard_id, node_id, difficulty=difficulty)
        self.peers = {}
        self.lock = threading.Lock()

    def status(self):
        with self.lock:
            return {
                "node_id": self.node_id,
                "shard_id": self.shard_id,
                "host": self.host,
                "port": self.port,
                "chain_length": len(self.blockchain.chain),
                "latest_hash": self.blockchain.latest_block.hash,
                "pending_transactions": len(self.blockchain.pending_transactions),
                "peer_count": len(self.peers),
            }

    def peer_list(self):
        with self.lock:
            return list(self.peers.values())

    def set_peers(self, peers):
        with self.lock:
            self.peers = {
                peer["node_id"]: peer
                for peer in peers
                if peer["node_id"] != self.node_id
            }

    def closest_peers(self, target_id, count):
        peers = self.peer_list()
        peers.append(
            {
                "node_id": self.node_id,
                "shard_id": self.shard_id,
                "host": self.host,
                "port": self.port,
            }
        )
        peers.sort(key=lambda peer: xor_distance(peer["node_id"], target_id))
        return peers[:count]


STATE = None


def request_json(method, peer, path, payload=None, timeout=2):
    url = f"http://{peer['host']}:{peer['port']}{path}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def broadcast_block(block):
    for peer in STATE.peer_list():
        if peer["shard_id"] != STATE.shard_id:
            continue
        try:
            request_json("POST", peer, "/block", {"block": block.to_dict()}, timeout=1)
        except Exception:
            pass


def shard_key(shard_id):
    return hash_to_id(f"shard:{shard_id}", STATE.id_bits)


def find_shard_broadcast(target_shard):
    matches = []
    messages = 0
    visited = []

    for peer in STATE.peer_list():
        messages += 1
        visited.append(peer["node_id"])
        try:
            status = request_json("GET", peer, "/status", timeout=1)
        except Exception:
            continue
        if status["shard_id"] == target_shard:
            matches.append(status)

    return {
        "success": bool(matches),
        "messages": messages,
        "hops": 1,
        "visited_node_ids": visited,
        "providers": matches,
    }


def find_shard_kademlia(target_shard):
    target_id = shard_key(target_shard)
    shortlist = STATE.closest_peers(target_id, STATE.k)
    queried = set()
    trace = []
    messages = 0
    hops = 0
    providers = []

    while True:
        shortlist.sort(key=lambda peer: xor_distance(peer["node_id"], target_id))
        candidates = [
            peer
            for peer in shortlist
            if peer["node_id"] not in queried and peer["node_id"] != STATE.node_id
        ][: STATE.alpha]
        if not candidates:
            break

        hops += 1
        round_queried = []
        previous_best = xor_distance(shortlist[0]["node_id"], target_id)

        for candidate in candidates:
            queried.add(candidate["node_id"])
            round_queried.append(candidate["node_id"])
            messages += 1
            try:
                response = request_json(
                    "POST",
                    candidate,
                    "/find_node",
                    {"target_id": target_id, "count": STATE.k},
                    timeout=1,
                )
            except Exception:
                continue

            for peer in response["closest"]:
                shortlist.append(peer)
                if peer["shard_id"] == target_shard:
                    providers.append(peer)

        trace.append({"round": hops, "queried": round_queried})
        shortlist = deduplicate_peers(shortlist)
        shortlist.sort(key=lambda peer: xor_distance(peer["node_id"], target_id))
        shortlist = shortlist[: STATE.k]

        current_best = xor_distance(shortlist[0]["node_id"], target_id)
        if current_best >= previous_best:
            unqueried = [
                peer
                for peer in shortlist
                if peer["node_id"] not in queried and peer["node_id"] != STATE.node_id
            ]
            if not unqueried:
                break

    for peer in shortlist:
        if peer["shard_id"] == target_shard:
            providers.append(peer)

    providers = deduplicate_peers(providers)
    return {
        "success": bool(providers),
        "messages": messages,
        "hops": hops,
        "visited_node_ids": list(queried),
        "trace": trace,
        "providers": providers,
    }


def deduplicate_peers(peers):
    unique = {}
    for peer in peers:
        unique[peer["node_id"]] = peer
    return list(unique.values())


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/status":
            self.send_json(STATE.status())
            return
        if parsed.path == "/chain":
            with STATE.lock:
                self.send_json({"chain": STATE.blockchain.to_list()})
            return
        if parsed.path == "/peers":
            self.send_json({"peers": STATE.peer_list()})
            return
        self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        payload = self.read_json()

        if parsed.path == "/peers":
            STATE.set_peers(payload.get("peers", []))
            self.send_json({"ok": True, "peer_count": len(STATE.peer_list())})
            return

        if parsed.path == "/transaction":
            with STATE.lock:
                transaction = payload.get("transaction", payload)
                transaction.setdefault("shard_id", STATE.shard_id)
                STATE.blockchain.add_transaction(transaction)
            self.send_json({"ok": True})
            return

        if parsed.path == "/mine":
            with STATE.lock:
                block = STATE.blockchain.mine_pending_transactions()
            broadcast_block(block)
            self.send_json({"ok": True, "block": block.to_dict()})
            return

        if parsed.path == "/block":
            block = Block.from_dict(payload["block"])
            with STATE.lock:
                accepted, reason = STATE.blockchain.add_block(block)
            self.send_json({"accepted": accepted, "reason": reason})
            return

        if parsed.path == "/find_node":
            target_id = int(payload["target_id"])
            count = int(payload.get("count", STATE.k))
            self.send_json({"closest": STATE.closest_peers(target_id, count)})
            return

        if parsed.path == "/find_shard_broadcast":
            target_shard = int(payload["target_shard"])
            self.send_json(find_shard_broadcast(target_shard))
            return

        if parsed.path == "/find_shard_kademlia":
            target_shard = int(payload["target_shard"])
            self.send_json(find_shard_kademlia(target_shard))
            return

        self.send_error(404)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def send_json(self, payload, status=200):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        return


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--node-id", type=int, required=True)
    parser.add_argument("--shard-id", type=int, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--id-bits", type=int, default=16)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--alpha", type=int, default=3)
    parser.add_argument("--difficulty", type=int, default=3)
    return parser.parse_args()


def main():
    global STATE
    args = parse_args()
    STATE = NodeState(
        node_id=args.node_id,
        shard_id=args.shard_id,
        host=args.host,
        port=args.port,
        id_bits=args.id_bits,
        k=args.k,
        alpha=args.alpha,
        difficulty=args.difficulty,
    )
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(
        f"node {args.node_id} shard {args.shard_id} listening on "
        f"http://{args.host}:{args.port}",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
