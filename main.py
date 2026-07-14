from game_state import *
from ismcts import *
import sys

def run_game():
    state = EuchreGameState(dealer=0)
    smart_team = 0
    move_count = 0
    max_moves = 500  # Safety limit
    
    while not state.game_over and move_count < max_moves:
        if state.active_player % 2 != smart_team:
            # Determine how non-ismcts team should play
            # best_move, stats = ISMCTS(root_state=state, max_iters=100)
            best_move = random.choice(state.get_legal_moves())
        else:
            best_move, stats = ISMCTS(root_state=state, max_iters=100)
        
        state.apply_move(best_move)  # Apply move AFTER the if/else, not inside
        move_count += 1
    
    if move_count >= max_moves:
        print(f"WARNING: Game hit move limit at T1={state.team1_score}, T2={state.team2_score}")
        return None
    
    winning_team = max([(1, state.team1_score), (2, state.team2_score)], key=lambda x: x[-1])[0]
    return winning_team

if __name__ == "__main__":
    team1_wins = 0
    team2_wins = 0
    failed_games = 0

    for i in range(10):  # Start with just 10 games
        print(f"Playing game {i+1}...")
        winner = run_game()
        if winner == 1:
            team1_wins += 1
        elif winner == 2:
            team2_wins += 1
        else:
            failed_games += 1
    
    print(f"\nResults after 10 games:")
    print(f"SMART TEAM (Team 1) WON: {team1_wins}")
    print(f"RANDOM TEAM (Team 2) WON: {team2_wins}")
    print(f"FAILED GAMES: {failed_games}")
