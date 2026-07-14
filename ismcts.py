from game_state import *
import math
import time
'''
Class for handling node information and creating game tree
'''
class Node:
    def __init__(self, prior_action=None, parent=None, prior_player=None):
        self.move = prior_action
        self.parent = parent
        self.prior_player = prior_player
        self.visits = 0
        self.children = []
        self.total_reward = 0
    
    '''
    Function to get untried moves out of possible legal moves
    '''
    def get_untried_moves(self, legal_moves):
        tried_moves = [child.move for child in self.children]
        return [move for move in legal_moves if move not in tried_moves]

    '''
    Function to get best child by UCB1 score
    '''
    def get_best_child(self, available_moves):
        legal_children = [child for child in self.children if child.move in available_moves]
        selected = max(legal_children, key=lambda c: (c.total_reward/c.visits) + math.sqrt(2 * math.log(c.parent.visits) / c.visits))
        return selected

    '''
    Function to add new child node
    '''
    def add_child(self, move, player):
        n = Node(prior_action=move, parent=self, prior_player=player)
        self.children.append(n)
        return n

    '''
    Function to update the node data
    '''

    def update_node(self, terminal_state, root_player, start_team1_score, start_team2_score):
        self.visits += 1

        team1_delta = terminal_state.team1_score - start_team1_score
        team2_delta = terminal_state.team2_score - start_team2_score

        root_team = root_player % 2

        if root_team == 0:  # Team 1
            net = team1_delta - team2_delta
        else:  # Team 2
            net = team2_delta - team1_delta

        # net ranges from -4 (opponent alone march) to +4 (own alone march)
        reward = (net + 4) / 8.0

        self.total_reward += reward
        

'''
Class for running simulation on root node; called from main game loop
'''

def ISMCTS(root_state: EuchreGameState, max_iters=10000):
    start_time = time.time()
    
    # Initialize root node
    root_node = Node()
    root_player = root_state.active_player
    root_state.hand_over = False

    # Track statistics
    total_determinizations = 0
    total_node_expansions = 0
    total_rollout_moves = 0

    # loop to do n determinizations
    for iter in range(max_iters):
        det_state = root_state.clone_and_determinize()
        total_determinizations += 1
        current_node = root_node

        start_team1_score = root_state.team1_score
        start_team2_score = root_state.team2_score

        # find leaf node (i.e. not fully expanded and not terminal)
        while (legal_moves := det_state.get_legal_moves()) and not current_node.get_untried_moves(legal_moves):
            # select node
            current_node = current_node.get_best_child(legal_moves)
            det_state.apply_move(current_node.move)

        # expand found leaf node
        untried_moves = current_node.get_untried_moves(det_state.get_legal_moves())
        if untried_moves and not det_state.hand_over:
            move = random.choice(untried_moves)
            player = det_state.active_player
            det_state.apply_move(move)
            current_node = current_node.add_child(move, player)
            total_node_expansions += 1

        # rollout
        rollout_moves = 0
        while (available_moves := det_state.get_legal_moves()) and not det_state.hand_over:
            det_state.apply_move(random.choice(available_moves))
            rollout_moves += 1
        total_rollout_moves += rollout_moves

        # backpropogate the results of full payout
        while current_node is not None:
            current_node.update_node(det_state, root_player, start_team1_score, start_team2_score)
            current_node = current_node.parent
    
    decision_time = time.time() - start_time

    if not root_node.children:
        # Fallback: return a random legal move
        return random.choice(root_state.get_legal_moves()), {
            'decision_time': decision_time,
            'determinizations': total_determinizations,
            'node_expansions': total_node_expansions,
            'avg_rollout_depth': total_rollout_moves / max_iters if max_iters > 0 else 0
        }

    # DEBUG_SECTION: take best child from root_node, this is our best move based on the playouts from above
    # print(f"\n=== ISMCTS Results for Player {root_player} ===")
    # print(f"Total iterations: {max_iters}")
    # print(f"Decision time: {decision_time:.3f}s")
    # print(f"Root node visits: {root_node.visits}")
    # print(f"Node expansions: {total_node_expansions}")
    # print(f"Avg rollout depth: {total_rollout_moves / max_iters:.1f}")
    # print("\nMove evaluations:")
    
    for child in sorted(root_node.children, key=lambda x: x.total_reward / x.visits, reverse=True):
        avg_reward = child.total_reward / child.visits
        # print(f"  {child.move:12s} - Visits: {child.visits:4d}, Avg Reward: {avg_reward:.3f}")

    best_child = max(root_node.children, key=lambda x: (x.total_reward / x.visits))
    # print(f"\n>>> Selected move: {best_child.move} (Time: {decision_time:.3f}s) <<<\n")
    
    stats = {
        'decision_time': decision_time,
        'determinizations': total_determinizations,
        'node_expansions': total_node_expansions,
        'avg_rollout_depth': total_rollout_moves / max_iters if max_iters > 0 else 0,
        'root_visits': root_node.visits,
        'best_move_visits': best_child.visits,
        'best_move_reward': best_child.total_reward / best_child.visits
    }

    return best_child.move, stats