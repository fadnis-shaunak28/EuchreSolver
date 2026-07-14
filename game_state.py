from copy import deepcopy
import numpy as np
from euchre_constants import *
import random

rand = random.seed()

TEAM1_PLAYERS = [0,2]
TEAM2_PLAYERS = [1,3]
NUM_PLAYERS = 4
NUM_TRICKS = 5

class EuchreGameState():
    def __init__(self, dealer, determinizing=False):
        # General game variables
        self.team1_score = 0
        self.team2_score = 0
        self.dealer = dealer
        self.played_cards = np.zeros([24])
        self.game_over = False

        # Only used for ISMCTS determinized state to track end of simulation
        self.hand_over = False
        self.final_tricks = [0, 0, 0, 0]

        # Hand variables
        self.called_alone = False
        self.skipped_player = None
        self.trump = None
        self.bidding_phase = True 
        self.bidding_passed = False
        self.passed_suit = None
        self.calling_player = None
        self.top_card_picked_up = False
        self.discarded_card = None
        self.player_hands = [set() for _ in range(NUM_PLAYERS)]
        self.current_trick = []
        self.active_player = (dealer + 1) % NUM_PLAYERS      # initial active player is left of dealer
        self.tricks_taken_by_player = [0, 0, 0, 0]
        self.top_card = None
        self.kitty = []
        self.lead_suit = None

        # deal initial cards and create kitty
        if not determinizing:
            self.deal()

    '''
    function to deal cards for initial game state or at the start of any hand
    '''
    def deal(self):
        cards = []
        for suit in SUITS:
            for card in CARD_VALUES:
                cards.append("".join([suit, card]))
        random.shuffle(cards)
        for i in range(NUM_PLAYERS):
            self.player_hands[i] = set(cards[i*5:i*5 + 5])

        self.top_card = cards[-4]
        self.kitty = cards[-3:]

    '''
    Function to get legal moves for the active player, so will use self.hands[self.active_player]
    '''
    def get_possible_suits(self, hand):
        possible_suits = set()
        for card in hand:
            if card[0] != self.passed_suit:
                possible_suits.add(card[0])
        return list(possible_suits)

    def get_weakest_card(self, hand):
        weakest_card = [None, 999]
        for card in hand:
            card_score = 0
            if card[0] == self.trump:
                if card[1] == "J":
                    card_score = 100
                else:
                    card_score = RANK_ORDER[card[1]] + 50
            elif (card[0] == LEFT_SUIT_INDEX[card[0]]) and (card[1] == "J"):
                card_score = 99
            else:
                card_score = RANK_ORDER[card[1]]

            if card_score <  weakest_card[1]:
                weakest_card = [card, card_score]
        
        return weakest_card[0]

    def get_legal_moves(self):
        hand = self.player_hands[self.active_player]
        if self.bidding_phase:
            options = []
            # first round of bidding on top card
            if self.active_player != self.dealer:
                options.append("PASS")
                if self.bidding_passed:
                    possible_suits = self.get_possible_suits(hand)
                    options.extend(possible_suits)
                    possible_alones = ["ALONE_" + suit for suit in possible_suits]
                    options.extend(possible_alones)
                else:
                    options.extend(["PICK", "ALONE"])
            else:
                if self.bidding_passed:
                    possible_suits = self.get_possible_suits(hand)
                    options.extend(possible_suits)
                    possible_alones = ["ALONE_" + suit for suit in possible_suits]
                    options.extend(possible_alones)
                else:
                    options.extend(["PASS", "PICK", "ALONE"])
            if not options:
                raise ValueError("NO LEGAL ACTION FOUND -- ERROR IN BIDDING PHASE")
            else:
                return options

        # no cards played yet, this player is lead so can play anything
        if not self.lead_suit:
            return list(hand)
        
        options = []
        for card in hand:
            # can only play matching the suit
            if card[0] == self.lead_suit:
                options.append(card)
        
        # if no matching suit cards then can play anything
        if not options:
            return list(hand)
        
        return options

    '''
    Function to apply move given back from policy in main game loop
    '''
    def apply_move(self, action):
        # print(f"PLAYER {self.active_player} --> {action}")
        next_player = (self.active_player + 1) % 4
        # Check if our action is a bidding action
        if action in BIDDING_ACTIONS:
            if action == "PASS":
                if self.active_player == self.dealer:
                    self.bidding_passed = True
                    self.passed_suit = self.top_card[0]
            elif action == "PICK":
                self.top_card_picked_up = True
                self.trump = self.top_card[0]
                hand = self.player_hands[self.dealer]
                card_to_discard = self.get_weakest_card(hand)
                hand.add(self.top_card)
                hand.remove(card_to_discard)
                self.bidding_phase = False
                self.calling_player = self.active_player
                next_player = (self.dealer + 1) % NUM_PLAYERS
            elif "ALONE" in action:
                self.called_alone = True
                self.calling_player = self.active_player
                next_player = (self.dealer + 1) % NUM_PLAYERS
                self.bidding_phase = False
                self.skipped_player = (self.calling_player + 2) % NUM_PLAYERS
                # alone on second round bidding
                if len(action) > 5:
                    self.trump = action[-1]
                # alone on top card
                else:
                    self.trump = self.top_card[0]
                    hand = self.player_hands[self.dealer]
                    card_to_discard = self.get_weakest_card(hand)
                    hand.add(self.top_card)
                    hand.remove(card_to_discard)
                    self.top_card_picked_up = True
                    self.bidding_phase = False

            else:
                self.trump = action
                self.bidding_phase = False
                self.calling_player = self.active_player
                next_player = (self.dealer + 1) % NUM_PLAYERS
                
        # Check if our action is a card to play
        elif action in CARD_TO_IDX:
            # play selected card and mark in played cards array
            hand = self.player_hands[self.active_player]
            if not hand:
                raise ValueError("HAND IS NON-EXISTENT, ATTEMPTING TO PLAY CARD FROM EMPTY HAND")
            
            # set lead trump
            if not self.current_trick:
                self.lead_suit = action[0]

            # play card and add to trick
            self.current_trick.append((self.active_player, action))
            self.played_cards[CARD_TO_IDX[action]] = 1
            hand.remove(action)
            
            # check if last card of trick and score
            trick_size = 3 if self.called_alone else 4
            if len(self.current_trick) == trick_size:
                winning_player = self._score_trick()
                self.tricks_taken_by_player[winning_player] += 1
                # print(f"PLAYED TRICK: {self.current_trick} WON BY PLAYER {winning_player}; TEAM 1 TRICKS : {self.tricks_taken_by_player[0] + self.tricks_taken_by_player[2]} ; TEAM 2 TRICKS: {self.tricks_taken_by_player[1] + self.tricks_taken_by_player[3]}")
                self.current_trick = []
                self.lead_suit = None
                next_player = winning_player
            
            if sum(self.tricks_taken_by_player) == 5:
                self.hand_over = True
                self.final_tricks = self.tricks_taken_by_player.copy()
                self._score_hand()
                self._redeal_hands()
                self.dealer = (self.dealer + 1) % NUM_PLAYERS
                next_player = (self.dealer + 1) % NUM_PLAYERS
        
        else:
            raise ValueError("INVALID ACTION: Card from current player not being played")

        self.game_over = self.game_over_check()
        if self.game_over:
            winning_team = max([(1, self.team1_score), (2, self.team2_score)], key=lambda x: x[-1])
            # print(f"TEAM {winning_team[0]} WINS! -- FINAL SCORE: TEAM1: {self.team1_score} - TEAM2: {self.team2_score}")

        if next_player == self.skipped_player:
            next_player = (next_player + 1) % NUM_PLAYERS

        self.active_player = next_player
        return
    
    def game_over_check(self):
        if (self.team1_score >= 10) or (self.team2_score >= 10):
            return True
        else:
            return False

    def _redeal_hands(self):
        self.current_trick = []
        self.lead_suit = None
        self.tricks_taken_by_player = [0, 0, 0, 0]
        self.trump = None
        self.played_cards = np.zeros(24)
        self.bidding_passed = False
        self.bidding_phase = True
        self.passed_suit = None
        self.calling_player = None
        self.discarded_card = None
        self.called_alone = False
        self.skipped_player = None
        self.deal()
        return

    def _score_hand(self):
        team1_tricks = self.tricks_taken_by_player[0] + self.tricks_taken_by_player[2]
        team2_tricks = self.tricks_taken_by_player[1] + self.tricks_taken_by_player[3]
        winning_team = max([(team1_tricks, 0), (team2_tricks, 1)], key=lambda x: x[0])[1]
        # print(winning_team)
        calling_team = self.calling_player % 2

        if self.called_alone:
            if calling_team == 0:  # Team 1 called alone
                if team1_tricks == 5:
                    self.team1_score += 4  # Alone march = 4 points
                    # print("TEAM 1 ALONE MARCH: +4 PTS")
                elif team1_tricks >= 3:
                    self.team1_score += 1  # Alone win (3-4 tricks) = 1 point
                    # print("TEAM 1 ALONE WIN: +1 PT")
                else:
                    self.team2_score += 2  # Alone euchred = 2 points to opponents
                    # print("TEAM 2 EUCHRED TEAM 1 ALONE: +2 PTS")
            else:  # Team 2 called alone
                if team2_tricks == 5:
                    self.team2_score += 4  # Alone march = 4 points
                    # print("TEAM 2 ALONE MARCH: +4 PTS")
                elif team2_tricks >= 3:
                    self.team2_score += 1  # Alone win (3-4 tricks) = 1 point
                    # print("TEAM 2 ALONE WIN: +1 PT")
                else:
                    self.team1_score += 2  # Alone euchred = 2 points to opponents
                    # print("TEAM 1 EUCHRED TEAM 2 ALONE: +2 PTS")

        elif team1_tricks == 5:
            self.team1_score += 2
            # print("TEAM 1 EUCHRED TEAM 2: +2 PTS")

        elif team2_tricks == 5:
            self.team2_score += 2
            # print("TEAM 2 EUCHRED TEAM 1: +2 PTS")
        
        # if team 2 calls and loses. odd idx is team 2
        elif calling_team != 0:
            if calling_team != winning_team:
                # team 2 gets set so team 1 gets 2
                self.team1_score += 2
                # print("TEAM 1 SET TEAM 2 ; T1 +2 PTS")
            else:
                self.team2_score += 1

        elif calling_team == 0:
            if calling_team != winning_team:
                self.team2_score += 2
                # print("TEAM 2 SET TEAM 1 ; T2 +2 PTS")
            else:
                self.team1_score += 1
        else:
            raise ValueError("SCORING OF HAND DID NOT FALL UNDER OPTIONS LISTED: WIN ALL 5, CALL AND WIN, CALL AND LOSE OR ANY ALONE OPTIONS")

        return
        
    def _score_trick(self):
        winning_player = None
        max_score = 0
        for player_idx, card in self.current_trick:
            card_score = 0
            if card[0] == self.trump:
                if card[1] == "J":
                    return player_idx
                card_score = RANK_ORDER[card[1]] + 40
            elif (card[0] == LEFT_SUIT_INDEX[self.trump]) and (card[1] == "J"):
                card_score = 100                
            elif card[0] == self.lead_suit:
                card_score = RANK_ORDER[card[1]] + 20
            else:
                card_score = RANK_ORDER[card[1]]
            
            if card_score > max_score:
                max_score = card_score
                winning_player = player_idx
                
        return winning_player

    def print_state_debug(self):
        state_string = ""
        state_string += f"TEAM1 SCORE: {self.team1_score}; TEAM2 SCORE: {self.team2_score}"
        state_string += "\n"
        state_string += f"TRUMP: {self.trump}; LEAD SUIT: {self.lead_suit}; DEALER: {self.dealer}; TOP CARD: {self.top_card}"
        state_string += "\n"

        for i in range(NUM_PLAYERS):
            state_string += f"PLAYER{i} HAND: {self.player_hands[i]}\n"
        
        print(state_string)
        return

    def clone_and_determinize(self):
        # clone state
        det_state = EuchreGameState(dealer=self.dealer, determinizing=True)

        det_state.team1_score = self.team1_score
        det_state.team2_score = self.team2_score
        det_state.played_cards = deepcopy(self.played_cards)
        det_state.game_over = self.game_over
        det_state.hand_over = self.hand_over
        det_state.final_tricks = deepcopy(self.final_tricks)

        det_state.called_alone = self.called_alone
        det_state.skipped_player = self.skipped_player
        det_state.trump = self.trump
        det_state.bidding_phase = self.bidding_phase
        det_state.bidding_passed = self.bidding_passed
        det_state.passed_suit = self.passed_suit
        det_state.discarded_card = self.discarded_card
        det_state.top_card_picked_up = self.top_card_picked_up
        det_state.calling_player = self.calling_player
        det_state.active_player = self.active_player
        det_state.lead_suit = self.lead_suit
        det_state.top_card = self.top_card
        det_state.kitty = deepcopy(self.kitty)
        det_state.current_trick = deepcopy(self.current_trick)
        det_state.tricks_taken_by_player = deepcopy(self.tricks_taken_by_player)        

        det_state.player_hands = [set() for _ in range(NUM_PLAYERS)]    
        # Copy the active player's hand exactly (this is known information)
        det_state.player_hands[self.active_player] = deepcopy(self.player_hands[self.active_player])
        # Build determinized deck from unseen cards
        determinized_deck = []
        known_hand = self.player_hands[self.active_player]

        # print(f"DEBUG: played_cards array: {self.played_cards}")
        # print(f"DEBUG: sum of played_cards: {sum(self.played_cards)}")
        # print(f"DEBUG: active player hand: {known_hand}")
        # print(f"DEBUG: active player hand size: {len(known_hand)}")
        
        total_cards_checked = 0
        cards_excluded_played = 0
        cards_excluded_known = 1 # always 1 due to top card being excluded from determinized deck
        cards_added = 0
        
        # checking which cards have been played and which are in the known hand of the active player, and adding the rest to the determinized deck
        for idx, seen_bool in enumerate(self.played_cards):
            card_val = IDX_TO_CARD[idx]
            total_cards_checked += 1
            
            if seen_bool:
                cards_excluded_played += 1
                continue
                
            if card_val in known_hand:
                cards_excluded_known += 1
                continue

            if card_val == self.top_card:
                continue
                
            determinized_deck.append(card_val)
            cards_added += 1
        
        # print(f"DEBUG: total cards checked: {total_cards_checked}")
        # print(f"DEBUG: cards excluded (played): {cards_excluded_played}")
        # print(f"DEBUG: cards excluded (in known hand): {cards_excluded_known}")
        # print(f"DEBUG: cards added to determinized deck: {cards_added}")
        
        random.shuffle(determinized_deck)
        # print(f"DEBUG: final determinized deck: {determinized_deck}")
        # print(f"DEBUG: determinized deck size: {len(determinized_deck)}")
        
        marker = 0
        for i, player_hand in enumerate(self.player_hands):
            if i == self.active_player:
                continue
            num_to_sample = len(player_hand)
            forced = []
            if (self.top_card_picked_up and i == self.dealer
                    and not self.played_cards[CARD_TO_IDX[self.top_card]]):
                forced = [self.top_card]
                num_to_sample -= 1
            sampled = determinized_deck[marker:marker + num_to_sample]
            marker += num_to_sample
            det_state.player_hands[i] = set(sampled + forced)
        
        return det_state
    
    

        
if __name__ == "__main__":
    state = EuchreGameState(0)
    det_state = state.clone_and_determinize()
    state.print_state_debug()
    det_state.print_state_debug()
