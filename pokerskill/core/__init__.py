from .cards import parse_cards, card_str, get_rank, get_suit, rank_value
from .board_analyzer import analyze_board
from .hand_analyzer import analyze_hand
from .action_line_recognizer import recognize_action_line
from .budget_system import calculate_budget, get_bet_size_suggestions
from .prompt_builder import build_prompt, build_baseline_prompt
from .schema import validate_game_state, ValidationError


def generate_prompt(state, use_skills=True):
    """Generate PokerSkill prompt for given game state.
    
    Args:
        state: Game state dictionary (either raw or validated)
        use_skills: Whether to include skill layers
    
    Returns:
        str: Complete prompt for LLM
    """
    if 'street' not in state:
        state = validate_game_state(state)
    
    hole_cards = state.get('hero_hole_cards', '')
    board_cards = state.get('board_cards', '')
    
    hand_analysis = analyze_hand(hole_cards, board_cards)
    board_analysis = analyze_board(board_cards)
    action_line = recognize_action_line(state)
    
    if use_skills:
        budget_info = calculate_budget(state, hand_analysis, board_analysis, action_line)
        prompt = build_prompt(state, hand_analysis, board_analysis, action_line, budget_info)
    else:
        budget_info = {}
        prompt = build_baseline_prompt(state)
    
    return prompt