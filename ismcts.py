from game_state import *
import math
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
    def update_node(self, terminal_state, root_player):
        self.visits += 1

        # Calculate tricks for each team
        team1_tricks = terminal_state.final_tricks[0] + terminal_state.final_tricks[2]
        team2_tricks = terminal_state.final_tricks[1] + terminal_state.final_tricks[3]
        
        root_team = root_player % 2
        
        if root_team == 0:  # Team 1
            reward = team1_tricks / 5.0
        else:  # Team 2
            reward = team2_tricks / 5.0

        
        self.total_reward += reward
        

'''
Class for running simulation on root node; called from main game loop
'''
def ISMCTS(root_state: EuchreGameState, max_iters=10000):
    
    # Initialize root node
    root_node = Node()
    root_player = root_state.active_player
    root_state.hand_over = False

    # loop to do n determinizations
    for iter in range(max_iters):
        det_state = root_state.clone_and_determinize()
        current_node = root_node

        # find leaf node (i.e. not fully expanded and not terminal)
        while (legal_moves :=det_state.get_legal_moves()) and not current_node.get_untried_moves(legal_moves):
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

        # rollout
        while (available_moves := det_state.get_legal_moves()) and not det_state.hand_over:
            det_state.apply_move(random.choice(available_moves))

        # backpropogate the results of full payout
        while current_node is not None:
            current_node.update_node(det_state, root_player)
            current_node = current_node.parent
    
    if not root_node.children:
        # Fallback: return a random legal move
        return random.choice(root_state.get_legal_moves())

    # take best child from root_node, this is our best move based on the playouts from above
    best_child = max(root_node.children, key=lambda x: (x.total_reward / x.visits))
    # print(f"\n>>> Selected move: {best_child.move} <<<\n")
    

    return best_child.move