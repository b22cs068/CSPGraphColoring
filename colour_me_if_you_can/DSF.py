import random
import copy

class CSP_AGENT:
    """
    CSP Agent with Forward Checking for Graph Coloring.
    - Moves randomly between visible nodes.
    - Uses forward checking to choose a color that does not violate future consistency.
    """

    def __init__(self, initial_state):
        print("CSP Agent with Forward Checking initialized.")
        pass

    def get_next_move(self, visible_state):
        """
        Moves randomly among visible nodes.
        """
        current_node = visible_state['current_node']
        visible_nodes = visible_state['visible_graph']['nodes']

        adjacent_nodes = [n for n in visible_nodes if n != current_node]
        if adjacent_nodes:
            move_to = random.choice(adjacent_nodes)
            print(f"Agent says: Moving randomly to '{move_to}'.")
            return {'action': 'move', 'node': move_to}
        else:
            print(f"Agent says: Nowhere to move. Staying at '{current_node}'.")
            return {'action': 'move', 'node': current_node}

    def get_color_for_node(self, node_to_color, visible_state):
        """
        Chooses a color for the node using Forward Checking.
        Ensures that coloring this node with a chosen color
        will not make any neighboring node impossible to color later.
        """
        visible_graph = visible_state['visible_graph']
        edges = visible_graph['edges']
        available_colors = visible_state['available_colors']
        node_colors = copy.deepcopy(visible_state['node_colors'])

        # Step 1: Gather all neighbor nodes of the node_to_color
        neighbors = set()
        for u, v in edges:
            if u == node_to_color:
                neighbors.add(v)
            elif v == node_to_color:
                neighbors.add(u)

        # Step 2: Determine already used colors by neighbors
        neighbor_colors = {node_colors[n] for n in neighbors if node_colors.get(n) is not None}

        # Step 3: Forward checking for each candidate color
        for color in available_colors:
            if color in neighbor_colors:
                continue  # Skip immediately conflicting color

            # Temporarily assign the color
            node_colors[node_to_color] = color

            # Perform forward checking:
            forward_ok = True
            for n in neighbors:
                if node_colors.get(n) is None:  # Uncolored neighbor
                    # Determine what colors remain possible for this neighbor
                    neighbor_neighbors = [v if u == n else u for (u, v) in edges if n in (u, v)]
                    used_by_adj = {node_colors[adj] for adj in neighbor_neighbors if node_colors.get(adj) is not None}
                    remaining_colors = [c for c in available_colors if c not in used_by_adj]
                    if len(remaining_colors) == 0:
                        forward_ok = False
                        break

            if forward_ok:
                print(f"Agent says: Choosing color '{color}' for node '{node_to_color}' (forward check passed).")
                return {'action': 'color', 'node': node_to_color, 'color': color}

        # Step 4: If no color passes forward checking, fall back to first non-conflicting or default color
        fallback_color = next((c for c in available_colors if c not in neighbor_colors), available_colors[0])
        print(f"Agent says: Dead end! Forced to pick '{fallback_color}' for '{node_to_color}'.")
        return {'action': 'color', 'node': node_to_color, 'color': fallback_color}
