import random
import copy
from collections import deque

class CSP_AGENT:
    """
    A CSP-based intelligent agent for graph coloring using
    Backtracking, Forward Checking, and Arc Consistency (AC-3).
    """

    def __init__(self, initial_state):
        """
        Initialize agent memory and domains.
        """
        print("CSP Agent with Backtracking + Forward Checking + Arc Consistency initialized.")
        self.colors = initial_state['available_colors']
        self.domains = {}  # node -> set(colors)
        self.adj = {}      # local adjacency view
        self.node_colors = {}

    # -------------------------------------------------------------
    #  Utility functions
    # -------------------------------------------------------------
    def update_from_visible_state(self, visible_state):
        """Synchronize visible subgraph into agent memory."""
        nodes = visible_state['visible_graph']['nodes']
        edges = visible_state['visible_graph']['edges']
        self.node_colors.update(visible_state['node_colors'])

        # Update adjacency list
        for u, v in edges:
            self.adj.setdefault(u, set()).add(v)
            self.adj.setdefault(v, set()).add(u)

        # Initialize domains for unseen nodes
        for n in nodes:
            if n not in self.domains:
                if self.node_colors.get(n) is not None:
                    # Fixed color → domain is single color
                    self.domains[n] = {self.node_colors[n]}
                else:
                    self.domains[n] = set(self.colors)

    def is_consistent(self, node, color):
        """Check if assigning color to node violates constraints."""
        for neighbor in self.adj.get(node, []):
            if self.node_colors.get(neighbor) == color:
                return False
        return True

    # -------------------------------------------------------------
    #  Arc Consistency (AC-3)
    # -------------------------------------------------------------
    def ac3(self, arcs=None):
        """Enforce local arc consistency."""
        if arcs is None:
            queue = deque([(Xi, Xj) for Xi in self.adj for Xj in self.adj[Xi]])
        else:
            queue = deque(arcs)

        while queue:
            (Xi, Xj) = queue.popleft()
            if self.revise(Xi, Xj):
                if not self.domains[Xi]:
                    return False
                for Xk in self.adj[Xi]:
                    if Xk != Xj:
                        queue.append((Xk, Xi))
        return True

    def revise(self, Xi, Xj):
        """Revise domain of Xi given Xj."""
        revised = False
        to_remove = set()
        for x in self.domains[Xi]:
            # Keep x only if some y in Dj supports it
            if not any(x != y for y in self.domains[Xj]):
                to_remove.add(x)
                revised = True
        self.domains[Xi] -= to_remove
        return revised

    # -------------------------------------------------------------
    #  Heuristics
    # -------------------------------------------------------------
    def select_unassigned_variable(self):
        """MRV: choose node with fewest remaining values."""
        unassigned = [n for n in self.domains if self.node_colors.get(n) is None]
        if not unassigned:
            return None
        return min(unassigned, key=lambda n: len(self.domains[n]))

    def order_domain_values(self, node):
        """LCV: prefer values that constrain neighbors least."""
        def conflicts(value):
            count = 0
            for nbr in self.adj.get(node, []):
                if self.node_colors.get(nbr) is None:
                    count += sum(1 for c in self.domains[nbr] if c == value)
            return count
        return sorted(self.domains[node], key=conflicts)

    # -------------------------------------------------------------
    #  Forward Checking
    # -------------------------------------------------------------
    def forward_check(self, node, color):
        """Remove incompatible colors from neighbors' domains."""
        for nbr in self.adj.get(node, []):
            if self.node_colors.get(nbr) is None and color in self.domains[nbr]:
                self.domains[nbr].remove(color)
                if not self.domains[nbr]:
                    return False
        return True

    # -------------------------------------------------------------
    #  Main game API
    # -------------------------------------------------------------
    def get_color_for_node(self, node_to_color, visible_state):
        """Choose color using CSP reasoning."""
        self.update_from_visible_state(visible_state)

        # Apply MRV + LCV + Forward Checking + AC-3
        possible_values = list(self.order_domain_values(node_to_color))
        domain_copy = copy.deepcopy(self.domains)

        for color in possible_values:
            if self.is_consistent(node_to_color, color):
                # Temporarily assign
                self.node_colors[node_to_color] = color

                # Forward check
                if not self.forward_check(node_to_color, color):
                    self.domains = domain_copy
                    self.node_colors[node_to_color] = None
                    continue

                # Arc consistency
                if self.ac3([(nbr, node_to_color) for nbr in self.adj.get(node_to_color, [])]):
                    print(f"Agent chose color '{color}' for '{node_to_color}' (CSP-consistent).")
                    return {'action': 'color', 'node': node_to_color, 'color': color}

                # Undo if failed
                self.domains = domain_copy
                self.node_colors[node_to_color] = None

        # If no color works → fallback
        fallback_color = random.choice(self.colors)
        print(f"Agent forced to pick fallback color '{fallback_color}' for '{node_to_color}'.")
        return {'action': 'color', 'node': node_to_color, 'color': fallback_color}

    def get_next_move(self, visible_state):
        """
        Move to next node using MRV (minimum domain size),
        instead of random walk.
        """
        self.update_from_visible_state(visible_state)
        current_node = visible_state['current_node']

        # Choose next uncolored node in visible range with smallest domain
        visible_nodes = visible_state['visible_graph']['nodes']
        candidates = [n for n in visible_nodes if self.node_colors.get(n) is None]

        if not candidates:
            print(f"Agent says: Staying at '{current_node}', all visible nodes colored.")
            return {'action': 'move', 'node': current_node}

        next_node = min(candidates, key=lambda n: len(self.domains.get(n, set())))
        print(f"Agent says: Moving to MRV node '{next_node}'.")
        return {'action': 'move', 'node': next_node}
