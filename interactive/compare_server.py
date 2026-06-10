import json
import random
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.lookup import KademliaLookup
from src.network import Network
from src.utils import hash_to_id, xor_distance


HOST = "127.0.0.1"
PORT = 8000
MAX_NODES = 5000


HTML = """
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Kademlia Sharding Lookup Comparison</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f7f8fb;
      --panel: #ffffff;
      --line: #d7dce5;
      --text: #172033;
      --muted: #667085;
      --broadcast: #e5484d;
      --kad: #16a34a;
      --start: #2563eb;
      --target: #d97706;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      padding: 22px 28px 12px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }
    h1 {
      margin: 0 0 6px;
      font-size: 24px;
      font-weight: 700;
    }
    main { padding: 18px 28px 28px; }
    .controls {
      display: grid;
      grid-template-columns: repeat(6, minmax(120px, 1fr));
      gap: 12px;
      align-items: end;
      margin-bottom: 16px;
    }
    label {
      display: grid;
      gap: 6px;
      font-size: 13px;
      color: var(--muted);
    }
    input {
      width: 100%;
      height: 36px;
      padding: 6px 9px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: white;
      color: var(--text);
      font-size: 14px;
    }
    button {
      height: 36px;
      border: 0;
      border-radius: 6px;
      background: #172033;
      color: white;
      font-weight: 650;
      cursor: pointer;
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin: 12px 0 16px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
    }
    .card h2 {
      margin: 0 0 12px;
      font-size: 15px;
    }
    .metric {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 6px 0;
      border-top: 1px solid #eef1f6;
      font-size: 14px;
    }
    .metric:first-of-type { border-top: 0; }
    .metric span:first-child { color: var(--muted); }
    .big {
      font-size: 32px;
      font-weight: 800;
      color: #0f766e;
      line-height: 1.1;
    }
    .viz {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }
    .canvasPanel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
    }
    .canvasTitle {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      font-size: 15px;
      font-weight: 700;
    }
    canvas {
      width: 100%;
      height: 420px;
      display: block;
      border: 1px solid #edf0f5;
      border-radius: 6px;
      background: #fbfcfe;
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 10px;
      color: var(--muted);
      font-size: 13px;
    }
    .dot {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      margin-right: 5px;
      vertical-align: -1px;
    }
    .status {
      min-height: 20px;
      color: var(--muted);
      font-size: 13px;
      margin: 4px 0 10px;
    }
    @media (max-width: 980px) {
      .controls { grid-template-columns: repeat(2, 1fr); }
      .cards, .viz { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Kademlia DHT Shard Lookup Comparison</h1>
  </header>
  <main>
    <section class="controls">
      <label>Node count <input id="nodes" type="number" min="2" max="5000" value="1000"></label>
      <label>Shard count <input id="shards" type="number" min="1" value="8"></label>
      <label>Target shard <input id="targetShard" type="number" min="0" value="3"></label>
      <label>k-bucket size <input id="k" type="number" min="1" value="8"></label>
      <label>Alpha <input id="alpha" type="number" min="1" value="3"></label>
      <button id="run">Run</button>
    </section>
    <div id="status" class="status"></div>
    <section class="cards">
      <div class="card">
        <h2>Broadcast</h2>
        <div class="metric"><span>Messages</span><strong id="bMessages">-</strong></div>
        <div class="metric"><span>Visited</span><strong id="bVisited">-</strong></div>
        <div class="metric"><span>Hops</span><strong id="bHops">-</strong></div>
        <div class="metric"><span>Success</span><strong id="bSuccess">-</strong></div>
      </div>
      <div class="card">
        <h2>Kademlia</h2>
        <div class="metric"><span>Messages</span><strong id="kMessages">-</strong></div>
        <div class="metric"><span>Visited</span><strong id="kVisited">-</strong></div>
        <div class="metric"><span>Hops</span><strong id="kHops">-</strong></div>
        <div class="metric"><span>Success</span><strong id="kSuccess">-</strong></div>
      </div>
      <div class="card">
        <h2>Reduction</h2>
        <div class="big" id="reduction">-</div>
        <div class="metric"><span>Start node</span><strong id="startNode">-</strong></div>
        <div class="metric"><span>Target shard</span><strong id="targetLabel">-</strong></div>
      </div>
    </section>
    <section class="viz">
      <div class="canvasPanel">
        <div class="canvasTitle"><span>Before: Broadcast</span><span id="broadcastCount"></span></div>
        <canvas id="broadcastCanvas"></canvas>
      </div>
      <div class="canvasPanel">
        <div class="canvasTitle"><span>After: Kademlia</span><span id="kademliaCount"></span></div>
        <canvas id="kademliaCanvas"></canvas>
      </div>
    </section>
    <div class="legend">
      <span><i class="dot" style="background:#cbd5e1"></i>Unvisited</span>
      <span><i class="dot" style="background:var(--start)"></i>Start</span>
      <span><i class="dot" style="background:var(--target)"></i>Target shard</span>
      <span><i class="dot" style="background:var(--broadcast)"></i>Broadcast visited</span>
      <span><i class="dot" style="background:var(--kad)"></i>Kademlia visited</span>
    </div>
  </main>
  <script>
    const $ = (id) => document.getElementById(id);

    function params() {
      return new URLSearchParams({
        nodes: $("nodes").value,
        shards: $("shards").value,
        target_shard: $("targetShard").value,
        k: $("k").value,
        alpha: $("alpha").value,
      });
    }

    async function run() {
      $("status").textContent = "Running simulation...";
      $("run").disabled = true;
      try {
        const res = await fetch("/api/compare?" + params().toString());
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Request failed");
        render(data);
        $("status").textContent = `Rendered ${data.nodes.length} nodes from a live simulation.`;
      } catch (error) {
        $("status").textContent = error.message;
      } finally {
        $("run").disabled = false;
      }
    }

    function render(data) {
      $("bMessages").textContent = data.broadcast.messages;
      $("bVisited").textContent = data.broadcast.visited_count;
      $("bHops").textContent = data.broadcast.hops;
      $("bSuccess").textContent = data.broadcast.success;
      $("kMessages").textContent = data.kademlia.messages;
      $("kVisited").textContent = data.kademlia.visited_count;
      $("kHops").textContent = data.kademlia.hops;
      $("kSuccess").textContent = data.kademlia.success;
      $("reduction").textContent = data.reduction.toFixed(2) + "%";
      $("startNode").textContent = `${data.start_node.id} / shard ${data.start_node.shard}`;
      $("targetLabel").textContent = data.target_shard;
      $("broadcastCount").textContent = `${data.broadcast.visited_count} visited`;
      $("kademliaCount").textContent = `${data.kademlia.visited_count} visited`;

      draw($("broadcastCanvas"), data, new Set(data.broadcast.visited_node_ids), "broadcast");
      draw($("kademliaCanvas"), data, new Set(data.kademlia.visited_node_ids), "kademlia");
    }

    function draw(canvas, data, visited, mode) {
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = Math.floor(rect.width * dpr);
      canvas.height = Math.floor(rect.height * dpr);
      const ctx = canvas.getContext("2d");
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, rect.width, rect.height);

      const radius = data.nodes.length > 1500 ? 2 : data.nodes.length > 600 ? 2.5 : 3.5;
      for (const node of data.nodes) {
        const x = node.x * rect.width;
        const y = node.y * rect.height;
        let color = "#cbd5e1";
        if (node.shard === data.target_shard) color = "#d97706";
        if (visited.has(node.id)) color = mode === "broadcast" ? "#e5484d" : "#16a34a";
        if (node.id === data.start_node.id) color = "#2563eb";

        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
      }
    }

    $("run").addEventListener("click", run);
    for (const id of ["nodes", "shards", "targetShard", "k", "alpha"]) {
      $(id).addEventListener("keydown", (event) => {
        if (event.key === "Enter") run();
      });
    }
    run();
  </script>
</body>
</html>
"""


def clamp_int(query, name, default, minimum, maximum=None):
    raw = query.get(name, [str(default)])[0]
    value = int(raw)
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def node_position(node_id, id_bits):
    x_key = hash_to_id(f"x:{node_id}", id_bits)
    y_key = hash_to_id(f"y:{node_id}", id_bits)
    return x_key / (2**id_bits - 1), y_key / (2**id_bits - 1)


def run_comparison(query):
    nodes = clamp_int(query, "nodes", 1000, 2, MAX_NODES)
    shards = clamp_int(query, "shards", 8, 1, nodes)
    target_shard = clamp_int(query, "target_shard", 0, 0, shards - 1)
    k = clamp_int(query, "k", 8, 1, 64)
    alpha = clamp_int(query, "alpha", 3, 1, 32)
    id_bits = clamp_int(query, "id_bits", 16, max(8, nodes.bit_length()), 32)
    seed = clamp_int(query, "seed", 42, 0)

    random.seed(seed)
    network = Network(id_bits=id_bits, k=k, shard_count=shards)
    network.create_nodes(nodes)
    network.bootstrap_routing_tables()
    network.register_shard_records()

    lookup = KademliaLookup(network, alpha=alpha, k=k)
    start_node = network.random_node()
    broadcast = lookup.broadcast_lookup_shard(start_node, target_shard)
    kademlia = lookup.lookup_shard(start_node, target_shard)

    reduction = 0.0
    if broadcast.messages:
        reduction = (broadcast.messages - kademlia.messages) / broadcast.messages * 100

    target_key = network.shard_manager.shard_key(target_shard)
    nodes_payload = []
    for node in network.nodes.values():
        x, y = node_position(node.node_id, id_bits)
        nodes_payload.append(
            {
                "id": node.node_id,
                "shard": node.shard_id,
                "x": x,
                "y": y,
                "distance_to_target": xor_distance(node.node_id, target_key),
            }
        )

    return {
        "settings": {
            "nodes": nodes,
            "shards": shards,
            "k": k,
            "alpha": alpha,
            "id_bits": id_bits,
            "seed": seed,
        },
        "target_shard": target_shard,
        "target_key": target_key,
        "start_node": {
            "id": start_node.node_id,
            "shard": start_node.shard_id,
        },
        "broadcast": result_payload(broadcast),
        "kademlia": result_payload(kademlia),
        "reduction": reduction,
        "nodes": nodes_payload,
    }


def result_payload(result):
    return {
        "success": result.success,
        "messages": result.messages,
        "hops": result.hops,
        "visited_count": result.visited_count,
        "visited_node_ids": result.visited_node_ids,
        "trace": result.trace,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_html(HTML)
            return
        if parsed.path == "/api/compare":
            self.send_compare(parse_qs(parsed.query))
            return
        self.send_error(404)

    def send_html(self, body):
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def send_compare(self, query):
        try:
            payload = run_comparison(query)
            status = 200
        except Exception as error:
            payload = {"error": str(error)}
            status = 400

        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        return


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Interactive comparison server running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    server.serve_forever()


if __name__ == "__main__":
    main()
