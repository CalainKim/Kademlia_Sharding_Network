from src.utils import xor_distance


class LookupResult:
    def __init__(
        self,
        success,
        messages,
        hops,
        visited_count,
        closest_nodes,
        visited_node_ids=None,
        trace=None,
    ):
        self.success = success
        self.messages = messages
        self.hops = hops
        self.visited_count = visited_count
        self.closest_nodes = closest_nodes
        self.visited_node_ids = visited_node_ids or []
        self.trace = trace or []


class KademliaLookup:
    def __init__(self, network, alpha=3, k=8):
        self.network = network
        self.alpha = alpha
        self.k = k

    def lookup_node(self, start_node, target_id):
        self.network.reset_message_count()
        shortlist = start_node.find_node(target_id, self.k)
        queried = set()
        trace = []
        hops = 0

        while True:
            shortlist.sort(key=lambda node: xor_distance(node.node_id, target_id))
            candidates = [node for node in shortlist if node.node_id not in queried]
            candidates = candidates[:self.alpha]

            if not candidates:
                break

            hops += 1
            previous_best = xor_distance(shortlist[0].node_id, target_id) if shortlist else None
            round_node_ids = []

            for candidate in candidates:
                queried.add(candidate.node_id)
                round_node_ids.append(candidate.node_id)
                response = self.network.send_find_node(start_node, candidate, target_id, self.k)
                shortlist.extend(response)

            trace.append(
                {
                    "round": hops,
                    "queried": round_node_ids,
                }
            )

            shortlist = self._deduplicate(shortlist)
            shortlist.sort(key=lambda node: xor_distance(node.node_id, target_id))
            shortlist = shortlist[:self.k]

            current_best = xor_distance(shortlist[0].node_id, target_id) if shortlist else None
            if previous_best is not None and current_best is not None and current_best >= previous_best:
                unqueried = [node for node in shortlist if node.node_id not in queried]
                if not unqueried:
                    break

        return LookupResult(
            success=bool(shortlist),
            messages=self.network.message_count,
            hops=hops,
            visited_count=len(queried),
            closest_nodes=shortlist,
            visited_node_ids=list(queried),
            trace=trace,
        )

    def lookup_shard(self, start_node, shard_id):
        target_id = self.network.shard_manager.shard_key(shard_id)
        result = self.lookup_node(start_node, target_id)
        providers = []
        for node in result.closest_nodes:
            # 꺼진 노드는 대답할 수 없으니 거기 저장된 기록은 읽지 않는다.
            if not node.online:
                continue
            providers.extend(
                provider
                for provider in node.get_shard_providers(shard_id)
                if provider.online
            )

        if not providers:
            providers = [
                node
                for node in result.closest_nodes
                if node.shard_id == shard_id and node.online
            ]

        result.success = bool(providers)
        result.closest_nodes = providers or result.closest_nodes
        return result

    def broadcast_lookup_shard(self, start_node, shard_id):
        self.network.reset_message_count()
        visited = 0
        found = False

        for node in self.network.nodes.values():
            if node.node_id == start_node.node_id:
                continue
            self.network.message_count += 1
            visited += 1
            # Broadcast intentionally floods every other node in one round.
            if node.online and node.shard_id == shard_id:
                found = True

        visited_node_ids = [
            node.node_id
            for node in self.network.nodes.values()
            if node.node_id != start_node.node_id
        ]

        return LookupResult(
            success=found,
            messages=self.network.message_count,
            hops=1,
            visited_count=visited,
            closest_nodes=[],
            visited_node_ids=visited_node_ids,
            trace=[
                {
                    "round": 1,
                    "queried": visited_node_ids,
                }
            ],
        )

    def _deduplicate(self, nodes):
        unique = {}
        for node in nodes:
            unique[node.node_id] = node
        return list(unique.values())
