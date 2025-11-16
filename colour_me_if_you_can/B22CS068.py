import random
from collections import deque, defaultdict
import copy

class B22CS068:
    """
    Corrected CSP agent:
    - Maintains discovered graph (nodes, edges, adjacency)
    - Maintains domains and known node_colors
    - Movement: prefer visible uncolored nodes; else move to node with most unknown neighbors (explore)
    - Coloring: solve CSP on the entire discovered graph (AC-3 + backtracking + LCV + forward-checking).
    """

    def __init__(self, initial_state):
        # discovered graph
        self.nodes = set()
        self.edges = set()  # set of frozenset
        self.adj = defaultdict(set)

        self.colors = list(initial_state.get("available_colors", []))
        self.domains = {}           # node -> list(colors)
        self.node_colors = {}       # node -> color or None
        self.pre_colored = {}       # node -> color (engine-supplied)
        self.agent_colored = set()  # nodes colored by agent
        self.visited = set()        # nodes ever visible to agent

        # initialize from initial visible state
        self.update_graph(initial_state)

    # ---------- graph helpers ----------
    def _add_node_if_absent(self, n):
        if n not in self.nodes:
            self.nodes.add(n)
            self.domains[n] = list(self.colors)
            self.node_colors.setdefault(n, None)

    def _add_edge(self, u, v):
        self._add_node_if_absent(u)
        self._add_node_if_absent(v)
        self.edges.add(frozenset({u, v}))
        self.adj[u].add(v)
        self.adj[v].add(u)

    def update_graph(self, visible_state):
        if visible_state is None:
            return

        visible_nodes = visible_state['visible_graph'].get('nodes', [])
        visible_edges = visible_state['visible_graph'].get('edges', [])
        visible_node_colors = visible_state.get('node_colors', {})

        # Add nodes and edges
        for n in visible_nodes:
            self._add_node_if_absent(n)
            self.visited.add(n)

        for e in visible_edges:
            if len(e) == 2:
                self._add_edge(e[0], e[1])

        # Update node colors (visible)
        for n, c in visible_node_colors.items():
            if c is not None:
                if n not in self.agent_colored:
                    self.pre_colored[n] = c
                self.node_colors[n] = c
                self.domains[n] = [c]
            else:
                self.node_colors.setdefault(n, None)
                self.domains.setdefault(n, list(self.colors))

    # ---------- move selection ----------
    def get_next_move(self, visible_state):
        self.update_graph(visible_state)
        current = visible_state['current_node']
        visible = visible_state['visible_graph']['nodes']
        visible_node_colors = visible_state['node_colors']

        candidates = [n for n in visible if visible_node_colors.get(n) is None]

        if candidates:
            def rem_vals(n):
                forbidden = {self.node_colors.get(nb) for nb in self.adj.get(n, []) if self.node_colors.get(nb) is not None}
                return len([c for c in self.domains.get(n, self.colors) if c not in forbidden])

            min_rv = min(rem_vals(n) for n in candidates)
            mrv_nodes = [n for n in candidates if rem_vals(n) == min_rv]

            preferred = [n for n in mrv_nodes if n in self.adj.get(current, []) and n != current]
            if preferred:
                choice = random.choice(preferred)
            else:
                choice = random.choice([n for n in mrv_nodes if n != current] or mrv_nodes)
            return {'action': 'move', 'node': choice}

        def unseen_neighbors(n):
            return sum(1 for nb in self.adj.get(n, []) if nb not in self.visited)

        explore_candidates = [n for n in visible if n != current]
        if explore_candidates:
            best = max(explore_candidates, key=lambda x: (unseen_neighbors(x), len(self.adj.get(x, []))))
            return {'action': 'move', 'node': best}

        return {'action': 'move', 'node': current}

    # ---------- CSP helpers ----------
    def _ac3(self, domains, adj):
        queue = deque()
        for x in adj:
            for y in adj[x]:
                queue.append((x, y))
        domains = {k: list(v) for k, v in domains.items()}
        while queue:
            xi, xj = queue.popleft()
            if self._revise(domains, xi, xj):
                if not domains[xi]:
                    return False, domains
                for xk in adj[xi]:
                    if xk != xj:
                        queue.append((xk, xi))
        return True, domains

    def _revise(self, domains, xi, xj):
        revised = False
        for a in list(domains.get(xi, [])):
            if not any(a != b for b in domains.get(xj, [])):
                domains[xi].remove(a)
                revised = True
        return revised

    def _order_values_lcv(self, var, domains, adj):
        counts = []
        for val in domains.get(var, []):
            elimination = sum(val in domains.get(nb, []) for nb in adj.get(var, []))
            counts.append((elimination, val))
        counts.sort(key=lambda x: x[0])
        return [v for _, v in counts]

    def _select_unassigned_mrv(self, assignment, domains, adj, unassigned):
        best = None
        best_count = None
        best_degree = None
        for var in unassigned:
            count = len(domains.get(var, []))
            degree = len(adj.get(var, []))
            if best is None or count < best_count or (count == best_count and degree > best_degree):
                best = var
                best_count = count
                best_degree = degree
        return best

    def _forward_check(self, var, val, domains, adj):
        removals = []
        for nb in adj.get(var, []):
            if val in domains.get(nb, []):
                domains[nb].remove(val)
                removals.append((nb, val))
                if not domains[nb]:
                    for rnb, rval in removals:
                        domains[rnb].append(rval)
                    return None
        return removals

    def _restore(self, domains, removals):
        for nb, val in removals:
            if val not in domains.get(nb, []):
                domains[nb].append(val)

    def _backtrack(self, variables, domains, adj, assignment, pre_colored):
        if len(assignment) == len(variables):
            return assignment
        unassigned = [v for v in variables if v not in assignment]
        var = self._select_unassigned_mrv(assignment, domains, adj, unassigned)
        if var is None:
            return assignment
        for val in self._order_values_lcv(var, domains, adj):
            if var in pre_colored and pre_colored[var] != val:
                continue
            conflict = any(assignment.get(nb) == val for nb in adj.get(var, []))
            if conflict:
                continue
            assignment[var] = val
            new_domains = copy.deepcopy(domains)
            removals = self._forward_check(var, val, new_domains, adj)
            if removals is not None:
                result = self._backtrack(variables, new_domains, adj, assignment, pre_colored)
                if result is not None:
                    return result
            del assignment[var]
        return None

    # ---------- color decision ----------
    def get_color_for_node(self, node_to_color, visible_state):
        self.update_graph(visible_state)

        if node_to_color in self.pre_colored:
            return {'action': 'color', 'node': node_to_color, 'color': self.pre_colored[node_to_color]}

    # Solve CSP on all discovered nodes (not just visible)
        variables = list(self.nodes)
        domains_copy = {v: list(self.domains.get(v, self.colors)) for v in variables}
        adj_copy = {v: set(self.adj.get(v, set())) for v in variables}
        assignment = {n: c for n, c in self.node_colors.items() if c is not None}
        precol = {n: c for n, c in self.pre_colored.items()}

        ac_ok, pruned = self._ac3(copy.deepcopy(domains_copy), adj_copy)
        if ac_ok:
            solution = self._backtrack(variables, pruned, adj_copy, dict(assignment), precol)
            if solution and node_to_color in solution:
                chosen = solution[node_to_color]
                self.node_colors[node_to_color] = chosen
                self.domains[node_to_color] = [chosen]
                self.agent_colored.add(node_to_color)
                return {'action': 'color', 'node': node_to_color, 'color': chosen}

    # ---- Local neighbor reassignment (new strategy) ----
        forbidden = {self.node_colors.get(nb) for nb in self.adj.get(node_to_color, []) if self.node_colors.get(nb) is not None}

    # Try a color that doesn't conflict with current neighbors
        for color in self.domains.get(node_to_color, self.colors):
            if color not in forbidden:
                chosen = color
                self.node_colors[node_to_color] = chosen
                self.domains[node_to_color] = [chosen]
                self.agent_colored.add(node_to_color)
                return {'action': 'color', 'node': node_to_color, 'color': chosen}

    # If all colors conflict, try to reassign neighbors (agent-colored only)
        for nb in self.adj.get(node_to_color, []):
            if nb in self.agent_colored:
                nb_forbidden = {self.node_colors.get(nnb) for nnb in self.adj.get(nb, []) if nnb != node_to_color and self.node_colors.get(nnb) is not None}
                for new_color in self.domains.get(nb, self.colors):
                    if new_color not in nb_forbidden:
                    # Reassign neighbor
                        self.node_colors[nb] = new_color
                        self.domains[nb] = [new_color]
                    # Now color the current node
                        for color in self.domains.get(node_to_color, self.colors):
                            if color != new_color:  # avoid conflict with this neighbor
                                self.node_colors[node_to_color] = color
                                self.domains[node_to_color] = [color]
                                self.agent_colored.add(node_to_color)
                                return {'action': 'color', 'node': node_to_color, 'color': color}

    # As last resort, pick random color
        chosen = random.choice(self.colors)
        self.node_colors[node_to_color] = chosen
        self.domains[node_to_color] = [chosen]
        self.agent_colored.add(node_to_color)
        return {'action': 'color', 'node': node_to_color, 'color': chosen}
