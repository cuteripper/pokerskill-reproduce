import argparse
import asyncio
import json
import os
import sys

from .core import generate_prompt, validate_game_state


def main():
    parser = argparse.ArgumentParser(
        prog="pokerskill",
        description="PokerSkill: LLM-based poker AI"
    )
    
    subparsers = parser.add_subparsers(dest="command")
    
    prompt_parser = subparsers.add_parser(
        "prompt",
        help="Generate PokerSkill prompt for a game state"
    )
    prompt_parser.add_argument("--input", "-i", type=str, help="JSON file with game state")
    prompt_parser.add_argument("--state", type=str, help="JSON string with game state")
    prompt_parser.add_argument("--no-skills", action="store_true", help="Disable skill layers")
    prompt_parser.add_argument("--output", "-o", type=str, help="Output file for prompt")
    
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze a game state"
    )
    analyze_parser.add_argument("--input", "-i", type=str, help="JSON file with game state")
    analyze_parser.add_argument("--state", type=str, help="JSON string with game state")
    
    args = parser.parse_args()
    
    if args.command == "prompt":
        _run_prompt(args)
    elif args.command == "analyze":
        _run_analyze(args)
    else:
        parser.print_help()
        sys.exit(1)


def _run_prompt(args):
    state = _load_state(args)
    prompt = generate_prompt(state, use_skills=not args.no_skills)
    
    if args.output:
        with open(args.output, "w") as f:
            f.write(prompt)
        print(f"Prompt written to {args.output}")
    else:
        print(prompt)


def _run_analyze(args):
    state = _load_state(args)
    
    from .core.board_analyzer import analyze_board
    from .core.hand_analyzer import analyze_hand
    from .core.action_line_recognizer import recognize_action_line
    from .core.budget_system import calculate_budget
    
    hole_cards = state.get('hero_hole_cards', '')
    board_cards = state.get('board_cards', '')
    
    hand_analysis = analyze_hand(hole_cards, board_cards)
    board_analysis = analyze_board(board_cards)
    action_line = recognize_action_line(state)
    budget_info = calculate_budget(state, hand_analysis, board_analysis, action_line)
    
    analysis = {
        'hand_analysis': hand_analysis,
        'board_analysis': board_analysis,
        'action_line': action_line,
        'budget_info': budget_info,
    }
    
    print(json.dumps(analysis, indent=2))


def _load_state(args):
    if args.input:
        with open(args.input, "r") as f:
            return json.load(f)
    elif args.state:
        return json.loads(args.state)
    else:
        print("Error: --input or --state is required", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()