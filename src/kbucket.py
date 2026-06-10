class KBucket:
    def __init__(self, range_min, range_max, k):
        self.range_min = range_min
        self.range_max = range_max
        self.k = k
        self.nodes = []

    def contains_distance(self, distance):
        return self.range_min <= distance < self.range_max

    def add_node(self, node):
        for index, existing in enumerate(self.nodes):
            if existing.node_id == node.node_id:
                self.nodes.pop(index)
                self.nodes.append(node)
                return True

        if len(self.nodes) < self.k:
            self.nodes.append(node)
            return True

        return False

    def get_nodes(self):
        return list(self.nodes)

