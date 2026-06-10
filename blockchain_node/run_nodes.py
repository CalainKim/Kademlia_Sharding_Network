import argparse
import json
import random
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import hash_to_id


HOST = "127.0.0.1"
PROCESSES = []
NODE_CONFIGS = []


DASHBOARD_HTML = """
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Local Blockchain Sharding Network</title>
  <style>
    :root {
      --bg: #f7f8fb;
      --panel: #fff;
      --line: #d7dce5;
      --text: #172033;
      --muted: #667085;
      --blue: #2563eb;
      --green: #16a34a;
      --red: #e5484d;
      --orange: #d97706;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--text);
      background: var(--bg);
    }
    header {
      padding: 16px 28px 10px;
      background: var(--panel);
      border-bottom: 1px solid var(--line);
    }
    h1 { margin: 0 0 5px; font-size: 24px; }
    main { padding: 14px 28px 28px; }
    .bar {
      display: grid;
      grid-template-columns: repeat(6, minmax(115px, 1fr));
      gap: 10px;
      align-items: end;
      margin-bottom: 10px;
    }
    label {
      display: grid;
      gap: 5px;
      min-width: 130px;
      font-size: 13px;
      color: var(--muted);
    }
    select, input, button {
      height: 36px;
      border-radius: 6px;
      border: 1px solid var(--line);
      background: #fff;
      padding: 6px 9px;
      font-size: 14px;
    }
    button {
      border: 0;
      background: #172033;
      color: white;
      font-weight: 700;
      cursor: pointer;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 12px;
      margin-top: 16px;
    }
    .node {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    .node.mined {
      border-color: var(--green);
      box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.14);
    }
    .node.received {
      border-color: var(--blue);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
    }
    .node h2 {
      margin: 0 0 8px;
      font-size: 15px;
      display: flex;
      justify-content: space-between;
    }
    .metric {
      display: flex;
      justify-content: space-between;
      border-top: 1px solid #eef1f6;
      padding: 5px 0;
      font-size: 13px;
    }
    .metric span:first-child { color: var(--muted); }
    .cards {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin: 10px 0 12px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 13px;
    }
    .card h2 { margin: 0 0 10px; font-size: 15px; }
    .big { font-size: 30px; font-weight: 800; color: #0f766e; }
    .viz {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
    }
    .viz h2 {
      margin: 0 0 8px;
      font-size: 15px;
    }
    canvas {
      width: 100%;
      height: 430px;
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
    .status { min-height: 20px; color: var(--muted); font-size: 13px; }
    @media (max-width: 900px) {
      .bar { grid-template-columns: repeat(2, 1fr); }
      .cards { grid-template-columns: 1fr; }
      canvas { height: 360px; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Localhost Blockchain Sharding Network</h1>
    <div class="status" id="status">Loading...</div>
  </header>
  <main>
    <section class="bar">
      <label>Mining node <select id="mineNode"></select></label>
      <button id="mine">Mine block</button>
      <label>Lookup start <select id="startNode"></select></label>
      <label>Target shard <input id="targetShard" type="number" min="0" value="0"></label>
      <button id="compare">Compare discovery</button>
    </section>
    <section class="viz">
      <h2>Interactive Network View</h2>
      <canvas id="canvas"></canvas>
      <div class="legend">
        <span><i class="dot" style="background:#cbd5e1"></i>Unvisited</span>
        <span><i class="dot" style="background:var(--blue)"></i>Start / mined</span>
        <span><i class="dot" style="background:var(--orange)"></i>Target shard</span>
        <span><i class="dot" style="background:var(--red)"></i>Broadcast visited</span>
        <span><i class="dot" style="background:var(--green)"></i>Kademlia visited / block pulse</span>
      </div>
    </section>
    <section class="cards">
      <div class="card">
        <h2>Broadcast Discovery</h2>
        <div class="metric"><span>Messages</span><strong id="bMessages">-</strong></div>
        <div class="metric"><span>Hops</span><strong id="bHops">-</strong></div>
        <div class="metric"><span>Success</span><strong id="bSuccess">-</strong></div>
      </div>
      <div class="card">
        <h2>Kademlia Discovery</h2>
        <div class="metric"><span>Messages</span><strong id="kMessages">-</strong></div>
        <div class="metric"><span>Hops</span><strong id="kHops">-</strong></div>
        <div class="metric"><span>Success</span><strong id="kSuccess">-</strong></div>
      </div>
      <div class="card">
        <h2>Reduction</h2>
        <div class="big" id="reduction">-</div>
        <div class="metric"><span>Real node servers</span><strong id="serverCount">-</strong></div>
      </div>
    </section>
    <section class="grid" id="nodes"></section>
  </main>
  <script>
    const $ = (id) => document.getElementById(id);
    let latestStatus = null;
    let latestCompare = null;
    let latestMine = null;
    let animationFrame = null;

    async function api(path, options = {}) {
      const res = await fetch(path, options);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Request failed");
      return data;
    }

    async function refresh() {
      try {
        latestStatus = await api("/api/status");
        renderStatus(latestStatus);
        draw();
        $("status").textContent = "Nodes are running on localhost ports.";
      } catch (error) {
        $("status").textContent = error.message;
      }
    }

    function renderStatus(data) {
      $("serverCount").textContent = data.nodes.length;
      const options = data.nodes.map((node, index) =>
        `<option value="${index}">Node ${node.node_id} / shard ${node.shard_id}</option>`
      ).join("");
      if ($("mineNode").options.length !== data.nodes.length) $("mineNode").innerHTML = options;
      if ($("startNode").options.length !== data.nodes.length) $("startNode").innerHTML = options;
      $("targetShard").max = data.shard_count - 1;

      $("nodes").innerHTML = data.nodes.map((node) => {
        let className = "node";
        if (latestMine && node.node_id === latestMine.from) className += " mined";
        if (latestMine && latestMine.recipients.includes(node.node_id)) className += " received";
        return `
        <article class="${className}">
          <h2><span>Node ${node.node_id}</span><span>Shard ${node.shard_id}</span></h2>
          <div class="metric"><span>Port</span><strong>${node.port}</strong></div>
          <div class="metric"><span>Chain length</span><strong>${node.chain_length}</strong></div>
          <div class="metric"><span>Peers</span><strong>${node.peer_count}</strong></div>
          <div class="metric"><span>Pending tx</span><strong>${node.pending_transactions}</strong></div>
        </article>
      `;
      }).join("");
    }

    async function mine() {
      $("status").textContent = "Mining block...";
      const mineIndex = Number($("mineNode").value);
      const before = latestStatus;
      await api("/api/mine?node=" + $("mineNode").value, { method: "POST" });
      await refresh();
      const minedNode = latestStatus.nodes[mineIndex];
      const recipients = latestStatus.nodes
        .filter((node) => node.shard_id === minedNode.shard_id && node.node_id !== minedNode.node_id)
        .map((node) => node.node_id);
      latestMine = {
        from: minedNode.node_id,
        shard: minedNode.shard_id,
        recipients,
        startedAt: performance.now(),
        duration: 2200,
      };
      renderStatus(latestStatus);
      startAnimation();
      $("status").textContent = "Block mined and broadcast to same-shard peers.";
    }

    async function compare() {
      $("status").textContent = "Running real HTTP shard discovery...";
      const qs = new URLSearchParams({
        start: $("startNode").value,
        target_shard: $("targetShard").value,
      });
      latestCompare = await api("/api/compare?" + qs.toString());
      $("bMessages").textContent = latestCompare.broadcast.messages;
      $("bHops").textContent = latestCompare.broadcast.hops;
      $("bSuccess").textContent = latestCompare.broadcast.success;
      $("kMessages").textContent = latestCompare.kademlia.messages;
      $("kHops").textContent = latestCompare.kademlia.hops;
      $("kSuccess").textContent = latestCompare.kademlia.success;
      $("reduction").textContent = latestCompare.reduction.toFixed(2) + "%";
      draw();
      $("status").textContent = "Discovery comparison complete.";
    }

    function startAnimation() {
      if (animationFrame) cancelAnimationFrame(animationFrame);
      const tick = () => {
        draw();
        if (latestMine && performance.now() - latestMine.startedAt < latestMine.duration) {
          animationFrame = requestAnimationFrame(tick);
        } else {
          animationFrame = null;
          latestMine = null;
          if (latestStatus) renderStatus(latestStatus);
          draw();
        }
      };
      animationFrame = requestAnimationFrame(tick);
    }

    function draw() {
      if (!latestStatus) return;
      const canvas = $("canvas");
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = Math.floor(rect.width * dpr);
      canvas.height = Math.floor(rect.height * dpr);
      const ctx = canvas.getContext("2d");
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, rect.width, rect.height);

      const nodes = latestStatus.nodes;
      const positions = new Map();
      nodes.forEach((node) => {
        const point = scatteredPoint(node.node_id);
        positions.set(node.node_id, {
          x: 24 + point.x * (rect.width - 48),
          y: 24 + point.y * (rect.height - 58),
        });
      });

      drawMinePulse(ctx, positions);
      drawNodes(ctx, nodes, positions);
    }

    function drawNodes(ctx, nodes, positions) {
      const kVisited = new Set(latestCompare?.kademlia.visited_node_ids || []);
      const bVisited = new Set(latestCompare?.broadcast.visited_node_ids || []);
      const targetShard = Number($("targetShard").value);
      const startIndex = Number($("startNode").value || 0);
      const startId = nodes[startIndex]?.node_id;
      const radius = nodes.length > 20 ? 7 : 10;

      nodes.forEach((node) => {
        const pos = positions.get(node.node_id);
        let color = "#cbd5e1";
        if (node.shard_id === targetShard) color = "#d97706";
        if (bVisited.has(node.node_id)) color = "#e5484d";
        if (kVisited.has(node.node_id)) color = "#16a34a";
        if (node.node_id === startId) color = "#2563eb";
        if (latestMine && latestMine.recipients.includes(node.node_id)) color = "#16a34a";
        if (latestMine && node.node_id === latestMine.from) color = "#2563eb";

        ctx.beginPath();
        ctx.arc(pos.x, pos.y, radius, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = "rgba(23, 32, 51, 0.18)";
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = "#172033";
        ctx.font = "11px -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif";
        ctx.textAlign = "center";
        if (nodes.length <= 20) {
          ctx.fillText(String(node.node_id).slice(0, 4), pos.x, pos.y + 24);
        }
      });
    }

    function drawMinePulse(ctx, positions) {
      if (!latestMine) return;
      const elapsed = performance.now() - latestMine.startedAt;
      const progress = Math.min(elapsed / latestMine.duration, 1);
      const source = positions.get(latestMine.from);
      if (!source) return;

      for (const recipientId of latestMine.recipients) {
        const target = positions.get(recipientId);
        if (!target) continue;

        ctx.strokeStyle = "rgba(37, 99, 235, 0.45)";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(source.x, source.y);
        ctx.lineTo(target.x, target.y);
        ctx.stroke();

        const pulseX = source.x + (target.x - source.x) * progress;
        const pulseY = source.y + (target.y - source.y) * progress;
        const pulseRadius = 7 + Math.sin(progress * Math.PI) * 5;
        ctx.beginPath();
        ctx.arc(pulseX, pulseY, pulseRadius, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(22, 163, 74, 0.85)";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(target.x, target.y, 17 + Math.sin(progress * Math.PI * 3) * 4, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(22, 163, 74, 0.38)";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }

    function scatteredPoint(nodeId) {
      const x = seededUnit(nodeId * 2654435761);
      const y = seededUnit((nodeId + 97) * 1597334677);
      return { x, y };
    }

    function seededUnit(seed) {
      let value = seed >>> 0;
      value ^= value << 13;
      value ^= value >>> 17;
      value ^= value << 5;
      return ((value >>> 0) % 10000) / 10000;
    }

    $("mine").addEventListener("click", mine);
    $("compare").addEventListener("click", compare);
    window.addEventListener("resize", draw);
    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""


def request_json(method, host, port, path, payload=None, timeout=2):
    url = f"http://{host}:{port}{path}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def start_node_processes(args):
    random.seed(args.seed)
    for index in range(args.nodes):
        node_id = hash_to_id(f"localhost-node:{index}", args.id_bits)
        while any(config["node_id"] == node_id for config in NODE_CONFIGS):
            node_id = random.getrandbits(args.id_bits)

        config = {
            "node_id": node_id,
            "shard_id": index % args.shards,
            "host": HOST,
            "port": args.base_port + index,
        }
        NODE_CONFIGS.append(config)

        command = [
            sys.executable,
            str(PROJECT_ROOT / "blockchain_node" / "node_server.py"),
            "--node-id",
            str(config["node_id"]),
            "--shard-id",
            str(config["shard_id"]),
            "--host",
            config["host"],
            "--port",
            str(config["port"]),
            "--id-bits",
            str(args.id_bits),
            "--k",
            str(args.k),
            "--alpha",
            str(args.alpha),
            "--difficulty",
            str(args.difficulty),
        ]
        process = subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        PROCESSES.append(process)


def wait_for_nodes(timeout=8):
    deadline = time.time() + timeout
    remaining = set(range(len(NODE_CONFIGS)))
    while remaining and time.time() < deadline:
        for index in list(remaining):
            config = NODE_CONFIGS[index]
            try:
                request_json("GET", config["host"], config["port"], "/status", timeout=0.5)
                remaining.remove(index)
            except Exception:
                pass
        time.sleep(0.1)
    if remaining:
        raise RuntimeError(f"{len(remaining)} node server(s) did not start")


def configure_peers():
    for config in NODE_CONFIGS:
        request_json(
            "POST",
            config["host"],
            config["port"],
            "/peers",
            {"peers": NODE_CONFIGS},
            timeout=2,
        )


def terminate_processes():
    for process in PROCESSES:
        if process.poll() is None:
            process.terminate()
    for process in PROCESSES:
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()


def collect_statuses():
    statuses = []
    for config in NODE_CONFIGS:
        status = request_json("GET", config["host"], config["port"], "/status", timeout=1)
        statuses.append(status)
    return statuses


class DashboardHandler(BaseHTTPRequestHandler):
    shard_count = 1

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_html(DASHBOARD_HTML)
            return
        if parsed.path == "/api/status":
            self.send_json(
                {
                    "nodes": collect_statuses(),
                    "shard_count": self.shard_count,
                }
            )
            return
        if parsed.path == "/api/compare":
            self.send_compare(parse_qs(parsed.query))
            return
        self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/mine":
            query = parse_qs(parsed.query)
            index = int(query.get("node", ["0"])[0])
            config = NODE_CONFIGS[index]
            tx = {
                "sender": "demo",
                "recipient": f"node:{config['node_id']}",
                "amount": 1,
                "shard_id": config["shard_id"],
            }
            request_json(
                "POST",
                config["host"],
                config["port"],
                "/transaction",
                {"transaction": tx},
                timeout=2,
            )
            result = request_json(
                "POST",
                config["host"],
                config["port"],
                "/mine",
                {},
                timeout=10,
            )
            self.send_json(result)
            return
        self.send_error(404)

    def send_compare(self, query):
        try:
            start = int(query.get("start", ["0"])[0])
            target_shard = int(query.get("target_shard", ["0"])[0])
            config = NODE_CONFIGS[start]
            payload = {"target_shard": target_shard}
            broadcast = request_json(
                "POST",
                config["host"],
                config["port"],
                "/find_shard_broadcast",
                payload,
                timeout=5,
            )
            kademlia = request_json(
                "POST",
                config["host"],
                config["port"],
                "/find_shard_kademlia",
                payload,
                timeout=5,
            )
            reduction = 0.0
            if broadcast["messages"]:
                reduction = (
                    (broadcast["messages"] - kademlia["messages"])
                    / broadcast["messages"]
                    * 100
                )
            self.send_json(
                {
                    "broadcast": broadcast,
                    "kademlia": kademlia,
                    "reduction": reduction,
                }
            )
        except Exception as error:
            self.send_json({"error": str(error)}, status=400)

    def send_html(self, body):
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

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
    parser.add_argument("--nodes", type=int, default=8)
    parser.add_argument("--shards", type=int, default=2)
    parser.add_argument("--base-port", type=int, default=5001)
    parser.add_argument("--dashboard-port", type=int, default=8100)
    parser.add_argument("--id-bits", type=int, default=16)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--alpha", type=int, default=3)
    parser.add_argument("--difficulty", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def validate_args(args):
    if args.nodes < 2:
        raise ValueError("nodes must be >= 2")
    if args.nodes > 30:
        raise ValueError("localhost network mode is capped at 30 nodes")
    if args.shards < 1 or args.shards > args.nodes:
        raise ValueError("shards must be in range [1, nodes]")
    if args.base_port <= 0 or args.dashboard_port <= 0:
        raise ValueError("ports must be positive")


def main():
    args = parse_args()
    validate_args(args)

    def shutdown(signum=None, frame=None):
        terminate_processes()
        raise SystemExit

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    start_node_processes(args)
    wait_for_nodes()
    configure_peers()

    DashboardHandler.shard_count = args.shards
    server = ThreadingHTTPServer((HOST, args.dashboard_port), DashboardHandler)
    url = f"http://{HOST}:{args.dashboard_port}"
    print(f"Started {args.nodes} local blockchain node servers.")
    print(f"Dashboard: {url}")
    print("Press Ctrl+C to stop all nodes.")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        server.serve_forever()
    finally:
        terminate_processes()


if __name__ == "__main__":
    main()
