#!/usr/bin/env python3
"""Run or watch the resumable three-player league."""
import argparse
import hashlib
import html
import importlib.util
import json
import math
import random
import secrets
import statistics
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engine import Game, GameConfig

ROOT = Path(__file__).resolve().parent


def portable_path(path):
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def write_embedded_replay(output_path, match_data):
    """Write a standalone replay using the repository's visualizer assets."""
    document = (ROOT / "visualizer/index.html").read_text(encoding="utf-8")
    data = json.dumps(match_data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    document = document.replace('<link rel="stylesheet" href="style.css">',
                                "<style>" + (ROOT / "visualizer/style.css").read_text(encoding="utf-8") + "</style>")
    document = document.replace('<script src="app.js"></script>',
                                '<script type="application/json" id="embedded-match-data">' + data + '</script>\n'
                                + '<script>' + (ROOT / "visualizer/app.js").read_text(encoding="utf-8") + '</script>')
    Path(output_path).write_text(document, encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def schedule(roster):
    # Seed-first order keeps every strategy's progress balanced after six games.
    return [
        {"number": number, "chaser_id": c["id"], "runner_id": r["id"], "seed": seed}
        for number, (seed, c, r) in enumerate(
            ((seed, c, r) for seed in roster["seeds"]
             for c in roster["participants"] for r in roster["participants"]
             if c["id"] != r["id"]), 1)
    ]


def rankings(roster, matches, role):
    items = []
    expected = 2 * len(roster["seeds"])
    for player in roster["participants"]:
        turns = [m["final_turn"] for m in matches if m[role + "_id"] == player["id"]]
        items.append({"id": player["id"], "name": player["name"], "games": len(turns),
                      "expected": expected, "median": statistics.median(turns) if turns else None})
    items.sort(key=lambda item: (item["median"] is None,
                                (item["median"] or 0) * (1 if role == "chaser" else -1)))
    previous = None
    rank = None
    for index, item in enumerate(items, 1):
        if item["median"] is not None and item["median"] != previous:
            rank = index
        item["rank"] = rank if item["median"] is not None else None
        previous = item["median"]
    return items


def validate_roster(roster):
    players = roster["participants"]
    if len(players) != 3 or len({p["id"] for p in players}) != 3:
        raise ValueError("参加者は異なるIDで3人登録してください")
    if any(not isinstance(p["id"], str) or not p["id"] or
           not isinstance(p["name"], str) or not p["name"] for p in players):
        raise ValueError("参加者のIDと名前は空でない文字列にしてください")
    seeds = roster["seeds"]
    if len(seeds) != 10 or len(set(seeds)) != 10 or any(type(s) is not int for s in seeds):
        raise ValueError("重複のない整数シードを10個指定してください")
    cfg = roster["game"]
    for key in ("num_chasers", "num_runners", "max_turns"):
        if type(cfg[key]) is not int or cfg[key] <= 0:
            raise ValueError(f"{key} は正の整数にしてください")
    for key in ("max_speed", "capture_distance"):
        if not isinstance(cfg[key], (int, float)) or not math.isfinite(cfg[key]) or cfg[key] <= 0:
            raise ValueError(f"{key} は正の有限数にしてください")
    timeout = roster.get("match_timeout_seconds", 300)
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("match_timeout_seconds は正の有限数にしてください")
    GameConfig(**cfg)


class League:
    def __init__(self, config_path, output_dir):
        self.roster = read_json(config_path)
        validate_roster(self.roster)
        self.output = Path(output_dir).resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        (self.output / "replays").mkdir(exist_ok=True)
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe(32)
        self.games = schedule(self.roster)
        self.pending = []
        files = {}
        for p in self.roster["participants"]:
            for role in ("chaser", "runner"):
                value = p.get(role, "")
                path = (ROOT / value).resolve() if value else None
                if path is None or not path.is_file():
                    self.pending.append(f"{p['name']} / {role} のコード待ち")
                    continue
                p[role] = portable_path(path)
                files[portable_path(path)] = digest(path)
        self.working_directory = (ROOT / self.roster.get("working_directory", ".")).resolve()
        if not self.working_directory.is_dir():
            raise ValueError("working_directory が見つかりません")
        for value in self.roster.get("assets", []):
            path = (ROOT / value).resolve()
            if not path.is_file():
                self.pending.append(f"追加ファイル待ち: {value}")
            else:
                files[portable_path(path)] = digest(path)
        # Detect rule changes as well as submitted source changes on resume.
        for path in sorted((ROOT / "engine").glob("*.py")):
            files[portable_path(path)] = digest(path)
        files[portable_path(__file__)] = digest(__file__)
        self.manifest = {"roster": self.roster, "source_hashes": files}
        self.state_path = self.output / "results.json"
        self.state = {"manifest": self.manifest, "matches": [], "last_error": None}
        if self.state_path.exists():
            self.state = read_json(self.state_path)
            saved = self.state["manifest"]
            expected_hashes = dict(files)
            saved_hashes = dict(saved["source_hashes"])
            complete = (len(self.state["matches"]) == len(self.games)
                        and sorted(({key: row[key] for key in ("number", "chaser_id", "runner_id", "seed")}
                                    for row in self.state["matches"]), key=lambda row: row["number"]) == self.games)
            if complete:
                # Completed results may be viewed after spectator/server maintenance.
                # Submitted bots, weights, engine, and tournament rules must still match.
                expected_hashes.pop("serve_tournament.py", None)
                saved_hashes.pop("serve_tournament.py", None)
            if saved["roster"] != self.roster or saved_hashes != expected_hashes:
                raise ValueError("保存済み大会と設定・コードが異なります。元に戻すか別の --output-dir を指定してください")
        elif not self.pending:
            write_json(self.state_path, self.state)

    def status(self):
        # Copy once so GET cannot observe a partly updated result.
        state = self.state
        matches = state["matches"]
        done = {m["number"] for m in matches}
        return {"participants": [{"id": p["id"], "name": p["name"]}
                                 for p in self.roster["participants"]],
                "game": self.roster["game"], "seeds": self.roster["seeds"],
                "schedule": self.games, "matches": matches, "pending": self.pending,
                "busy": self.lock.locked(), "last_error": state["last_error"],
                "next": next((g for g in self.games if g["number"] not in done), None),
                "chasers": rankings(self.roster, matches, "chaser"),
                "runners": rankings(self.roster, matches, "runner"), "token": self.token}

    def run_one(self, number):
        if not self.lock.acquire(blocking=False):
            raise ValueError("別の試合を実行中です")
        try:
            if self.pending:
                raise ValueError("参加コードが揃っていません。登録後にサーバーを再起動してください")
            game = next((g for g in self.games if g["number"] == number), None)
            if game is None:
                raise ValueError("存在しない試合です")
            existing = next((m for m in self.state["matches"] if m["number"] == number), None)
            if existing:
                return existing  # Idempotent retries never execute an already scored game.
            if number != self.status()["next"]["number"]:
                raise ValueError("次の試合を選んでください")
            for path, expected in self.manifest["source_hashes"].items():
                path = ROOT / path
                if not Path(path).is_file() or digest(path) != expected:
                    raise ValueError("大会開始後にコードが変更されています。元に戻して再実行してください")
            with tempfile.TemporaryDirectory(prefix="tag-tournament-") as directory:
                job = Path(directory) / "job.json"
                result_path = Path(directory) / "result.json"
                write_json(job, {"roster": self.roster, "game": game})
                process = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve()), "--worker", str(job), str(result_path)],
                    cwd=self.working_directory, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                    timeout=self.roster.get("match_timeout_seconds", 300))
                if process.returncode or not result_path.exists():
                    raise ValueError("試合プロセスが終了しました: " + process.stderr[-1500:])
                result = read_json(result_path)
            if "error" in result:
                raise ValueError(result["error"])
            # Commit only complete, error-free games; errors never enter the medians.
            replay = f"replays/game_{number:03d}.html"
            result["league"] = game | {
                "chaser": next(p["name"] for p in self.roster["participants"] if p["id"] == game["chaser_id"]),
                "runner": next(p["name"] for p in self.roster["participants"] if p["id"] == game["runner_id"])}
            replay_path = self.output / replay
            write_embedded_replay(str(replay_path), result)
            document = replay_path.read_text(encoding="utf-8")
            label = (f"第{number}試合 · {result['league']['chaser']} (C) vs "
                     f"{result['league']['runner']} (R) · Seed {game['seed']}")
            document = document.replace("<title>Tag Battle - Web Visualizer</title>",
                                        "<title>" + html.escape(label) + "</title>")
            document = document.replace("WEB REPLAY VISUALIZER", html.escape(label))
            replay_path.write_text(document, encoding="utf-8")
            row = game | {"final_turn": result["final_turn"],
                          "survivors": result["surviving_runners"], "replay_url": "/" + replay}
            updated = self.state | {"matches": self.state["matches"] + [row], "last_error": None}
            write_json(self.state_path, updated)
            self.state = updated
            return row
        except Exception as error:
            message = ("制限時間を超えました。結果は未集計です。" if isinstance(error, subprocess.TimeoutExpired)
                       else str(error))
            updated = self.state | {"last_error": message}
            if not self.pending:
                write_json(self.state_path, updated)
            self.state = updated
            raise ValueError(message) from error
        finally:
            self.lock.release()


def worker(job_path, result_path):
    """Fresh process per seed resets imports, module globals, and random state."""
    try:
        job = read_json(job_path)
        roster, game = job["roster"], job["game"]
        errors = []
        # Seed every RNG used by the submitted strategies, without editing their code.
        random_libraries = []
        for name in ("numpy", "torch"):
            if importlib.util.find_spec(name) is not None:
                random_libraries.append(__import__(name))

        def seed_random():
            random.seed(game["seed"])
            for library in random_libraries:
                if library.__name__ == "numpy":
                    library.random.seed(game["seed"] % (2 ** 32))
                else:
                    library.manual_seed(game["seed"])

        def commander(role):
            player = next(p for p in roster["participants"] if p["id"] == game[role + "_id"])
            seed_random()
            spec = importlib.util.spec_from_file_location("submitted_" + role, ROOT / player[role])
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            command = getattr(module, "commander", None)
            if not callable(command):
                raise ValueError(f"{player['name']} / {role}: commander 関数がありません")

            def call(chasers, runners, turn):
                try:
                    command(chasers, runners, turn)
                except Exception as error:
                    errors.append(f"{player['name']} / {role} / turn {turn}: {type(error).__name__}: {error}")
                    raise
            return call

        chaser, runner = commander("chaser"), commander("runner")
        seed_random()
        match = Game(GameConfig(**roster["game"], seed=game["seed"]), chaser, runner)
        while not match.state.is_finished:
            match.step()
            if errors:
                raise ValueError("AI例外のため未集計: " + "; ".join(errors))
        write_json(result_path, match.get_match_data())
    except Exception as error:
        write_json(result_path, {"error": f"{type(error).__name__}: {error}"})


def handler_for(league):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, data, content_type="application/json; charset=utf-8"):
            body = json.dumps(data, ensure_ascii=False).encode() if isinstance(data, dict) else data
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/api/status":
                return self.send(200, league.status())
            assets = {"/": (ROOT / "tournament/index.html", "text/html; charset=utf-8"),
                      "/app.js": (ROOT / "tournament/app.js", "text/javascript; charset=utf-8"),
                      "/style.css": (ROOT / "tournament/style.css", "text/css; charset=utf-8"),
                      "/results.json": (league.state_path, "application/json; charset=utf-8")}
            if path in assets:
                file, mime = assets[path]
            elif path.startswith("/replays/"):
                file = (league.output / path.lstrip("/")).resolve()
                if file.parent != league.output / "replays" or file.suffix != ".html":
                    return self.send(404, {"error": "Not found"})
                mime = "text/html; charset=utf-8"
            else:
                return self.send(404, {"error": "Not found"})
            if not file.is_file():
                return self.send(404, {"error": "Not found"})
            body = file.read_bytes()
            self.send(200, body, mime)

        def do_POST(self):
            if self.path != "/api/run":
                return self.send(404, {"error": "Not found"})
            if self.headers.get("X-League-Token") != league.token:
                return self.send(403, {"error": "画面を再読み込みしてください"})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length < 4096:
                    raise ValueError("不正なリクエストです")
                payload = json.loads(self.rfile.read(length))
                number = payload["number"]
                if type(number) is not int:
                    raise ValueError("試合番号は整数で指定してください")
                self.send(200, league.run_one(number))
            except (ValueError, KeyError, TypeError) as error:
                self.send(409, {"error": str(error)})
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "tournament/roster.json"))
    parser.add_argument("--output-dir", default=str(ROOT / "tournament/results"))
    parser.add_argument("--port", type=int, default=8010)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--view", action="store_true", help="観戦ページをブラウザで開く")
    mode.add_argument("--run-all", action="store_true", help="残りの全試合を順番に実行する")
    args = parser.parse_args()
    league = League(args.config, args.output_dir)
    if args.run_all:
        completed = {row["number"] for row in league.state["matches"]}
        for game in league.games:
            number = game["number"]
            if number in completed:
                continue
            try:
                row = league.run_one(number)
            except ValueError as error:
                parser.exit(1, f"第{number}試合: {error}\n")
            print(f"第{number}/{len(league.games)}試合: {row['final_turn']}ターン", flush=True)
        print(f"結果: {league.state_path}")
        return
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(league))
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"観戦ページ: {url}\n6カード × 10シード = 60試合。ボタンを押すまで対戦しません。", flush=True)
    if args.view:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3])
    else:
        main()
