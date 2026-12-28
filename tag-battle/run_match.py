#!/usr/bin/env python3
"""
CLI runner for Tag Battle simulation matches.
"""

import os
import sys
import json
import argparse
import datetime
import importlib
import importlib.util
import inspect
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import Optional, Tuple, List, Callable

from engine.config import GameConfig
from engine.game import Game
from engine.gif_exporter import export_gif


def start_visualizer_server(log_rel_path: str, port: int = 8000) -> None:
    """Start a lightweight HTTP server and open the browser visualizer."""
    root_dir = os.path.dirname(os.path.abspath(__file__))

    class CustomHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=root_dir, **kwargs)

        def log_message(self, format, *args):
            pass  # Quiet logging

    server = None
    for p in range(port, port + 20):
        try:
            server = HTTPServer(("127.0.0.1", p), CustomHandler)
            port = p
            break
        except OSError:
            continue

    if server is None:
        print("[Error] Could not find an open port for visualizer server.")
        return

    url = f"http://127.0.0.1:{port}/visualizer/index.html?log=/{log_rel_path}"
    print(f"\n[Visualizer] Serving at {url}")
    print("[Visualizer] Opening browser... Press Ctrl+C to stop server.")

    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Visualizer] Server stopped.")


def load_commander_from_path(file_or_module_path: str, role: str) -> Callable:
    """Dynamically load a commander function from a file path or module name."""
    if not os.path.exists(file_or_module_path) and not file_or_module_path.endswith(".py"):
        # Try as python module path
        try:
            module = importlib.import_module(file_or_module_path)
        except ModuleNotFoundError:
            # Maybe path relative to current working directory
            py_path = file_or_module_path.replace(".", "/") + ".py"
            if os.path.exists(py_path):
                file_or_module_path = py_path
            else:
                raise FileNotFoundError(f"Cannot find bot at '{file_or_module_path}'")

    if os.path.exists(file_or_module_path):
        abs_path = os.path.abspath(file_or_module_path)
        module_name = f"dynamic_bot_{role}_{os.path.splitext(os.path.basename(file_or_module_path))[0]}"
        spec = importlib.util.spec_from_file_location(module_name, abs_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load spec for '{file_or_module_path}'")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

    # 1. Look for 'commander' function
    if hasattr(module, "commander") and callable(module.commander):
        return module.commander

    # 2. Look for 'step' function
    if hasattr(module, "step") and callable(module.step):
        return module.step

    # 3. Look for role-named function ('chaser_commander', 'runner_commander')
    for func_name in [f"{role}_commander", f"{role}_step", role]:
        if hasattr(module, func_name) and callable(getattr(module, func_name)):
            return getattr(module, func_name)

    raise ValueError(
        f"Module '{file_or_module_path}' does not define a 'commander(chasers, runners, turn)' or 'step(...)' function."
    )


def main():
    parser = argparse.ArgumentParser(
        description="Run a Tag Battle simulation match between Chasers and Runners."
    )
    # Bots
    parser.add_argument(
        "--chaser",
        "-c",
        required=True,
        help="Path to chaser bot file (.py) or module (e.g. tournament/submissions/ichinose_chaser.py)",
    )
    parser.add_argument(
        "--runner",
        "-r",
        required=True,
        help="Path to runner bot file (.py) or module (e.g. tournament/submissions/taisa_runner.py)",
    )

    # Output options
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Path to output match log JSON file (default: logs/match_YYYYMMDD_HHMMSS.json)",
    )
    parser.add_argument(
        "--gif",
        "-g",
        default=None,
        help="Optional path to output match animated GIF (e.g. match.gif)",
    )
    parser.add_argument(
        "--view",
        "-v",
        action="store_true",
        help="Automatically open replay in web browser after simulation",
    )

    # Simulation parameters
    parser.add_argument(
        "--num-chasers", type=int, default=5, help="Number of chasers (default: 5)"
    )
    parser.add_argument(
        "--num-runners", type=int, default=10, help="Number of runners (default: 10)"
    )
    parser.add_argument(
        "--speed", type=float, default=0.02, help="Max speed per turn (default: 0.02)"
    )
    parser.add_argument(
        "--capture-dist",
        type=float,
        default=0.02,
        help="Capture distance threshold (default: 0.02)",
    )
    parser.add_argument(
        "--max-turns", type=int, default=10000, help="Max turn limit (default: 10000)"
    )
    parser.add_argument(
        "--seed", type=int, default=None, help="Random seed for deterministic matches"
    )
    parser.add_argument(
        "--init-chasers",
        type=str,
        default=None,
        help='JSON string of custom initial chaser coords, e.g. "[[0.2, 0.2], [0.8, 0.8]]"',
    )
    parser.add_argument(
        "--init-runners",
        type=str,
        default=None,
        help='JSON string of custom initial runner coords, e.g. "[[0.5, 0.5]]"',
    )

    args = parser.parse_args()

    # Parse initial coordinates if provided
    init_chasers = json.loads(args.init_chasers) if args.init_chasers else None
    init_runners = json.loads(args.init_runners) if args.init_runners else None

    # Construct Config
    config = GameConfig(
        num_chasers=args.num_chasers,
        num_runners=args.num_runners,
        max_speed=args.speed,
        capture_distance=args.capture_dist,
        max_turns=args.max_turns,
        seed=args.seed,
        initial_chasers=init_chasers,
        initial_runners=init_runners,
    )

    # Load Bots
    print("=" * 60)
    print("  TAG BATTLE SIMULATOR")
    print("=" * 60)
    print(f"[*] Loading Chaser : {args.chaser}")
    chaser_func = load_commander_from_path(args.chaser, role="chaser")
    print(f"[*] Loading Runner : {args.runner}")
    runner_func = load_commander_from_path(args.runner, role="runner")

    # Run Simulation
    print(f"[*] Starting match (Chasers: {config.num_chasers}, Runners: {config.num_runners}, Max Turns: {config.max_turns})...")
    game = Game(config, chaser_func, runner_func)
    match_data = game.run()

    # Match Summary
    score = match_data["score"]
    captured = match_data["captured_runners"]
    surviving = match_data["surviving_runners"]

    print("\n" + "=" * 60)
    print("  MATCH RESULTS")
    print("=" * 60)
    print(f"  Final Score (Turns Survived): {score} / {config.max_turns}")
    print(f"  Captured Runners            : {captured} / {config.num_runners}")
    print(f"  Surviving Runners           : {surviving} / {config.num_runners}")
    if surviving == 0:
        print(f"  Outcome                     : Chasers wiped out all runners in {score} turns!")
    else:
        print(f"  Outcome                     : Runners survived {config.max_turns} turns ({surviving} remaining)!")
    print("=" * 60 + "\n")

    # Determine output JSON path
    if args.output:
        log_path = args.output
    else:
        os.makedirs("logs", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join("logs", f"match_{timestamp}.json")

    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(match_data, f, indent=2)
    print(f"[+] Match log saved to: {log_path}")

    # Export GIF if requested
    if args.gif:
        print(f"[*] Generating GIF animation to {args.gif}...")
        gif_path = export_gif(match_data, args.gif)
        print(f"[+] Animated GIF saved to: {gif_path}")

    # Launch Visualizer if requested
    if args.view:
        rel_log_path = os.path.relpath(log_path, os.path.dirname(os.path.abspath(__file__)))
        start_visualizer_server(rel_log_path)


if __name__ == "__main__":
    main()
