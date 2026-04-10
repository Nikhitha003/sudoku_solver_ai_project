from __future__ import annotations

import html
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from sudoku_ai import find_board_conflicts, get_hint, get_puzzle, is_solved, normalize_board, solve_board

HOST = "127.0.0.1"
PORT = 8000

BASE_SCORE = {"easy": 900, "medium": 1400, "hard": 2100}
STATS = {
    "easy": {"played": 0, "won": 0, "best_time": None, "best_score": None},
    "medium": {"played": 0, "won": 0, "best_time": None, "best_score": None},
    "hard": {"played": 0, "won": 0, "best_time": None, "best_score": None},
}


def parse_form_board(form):
    board = []
    for row in range(9):
        current_row = []
        for col in range(9):
            raw_value = form.get(f"cell_{row}_{col}", ["0"])[0].strip()
            current_row.append(int(raw_value) if raw_value.isdigit() else 0)
        board.append(current_row)
    return normalize_board(board)


def parse_json_board(raw_value, fallback):
    if not raw_value:
        return fallback
    return normalize_board(json.loads(raw_value))


def parse_int(form, key, default=0):
    raw_value = form.get(key, [str(default)])[0]
    try:
        return int(raw_value)
    except ValueError:
        return default


def parse_float(form, key, default=0.0):
    raw_value = form.get(key, [str(default)])[0]
    try:
        return float(raw_value)
    except ValueError:
        return default


def format_time(total_seconds):
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:02d}"


def compute_score(difficulty, elapsed_seconds, moves, hints_used, checks_used, solved_by_ai, solved):
    base = BASE_SCORE.get(difficulty, 900)
    time_penalty = elapsed_seconds * {"easy": 2, "medium": 3, "hard": 4}[difficulty]
    move_penalty = max(0, moves - 18) * 4
    hint_penalty = hints_used * 90
    check_penalty = checks_used * 25
    solve_penalty = 600 if solved_by_ai else 0
    score = base - time_penalty - move_penalty - hint_penalty - check_penalty - solve_penalty
    if solved:
        score += {"easy": 120, "medium": 220, "hard": 380}[difficulty]
    return max(0, score)


def update_stats(difficulty, elapsed_seconds, score):
    stats = STATS[difficulty]
    stats["won"] += 1
    if stats["best_time"] is None or elapsed_seconds < stats["best_time"]:
        stats["best_time"] = elapsed_seconds
    if stats["best_score"] is None or score > stats["best_score"]:
        stats["best_score"] = score


def create_state(puzzle, status, hint):
    difficulty = puzzle["difficulty"]
    STATS[difficulty]["played"] += 1
    started_at = int(time.time())
    return {
        "board": puzzle["board"],
        "original": puzzle["board"],
        "difficulty": difficulty,
        "status": status,
        "status_class": "",
        "hint": hint,
        "conflicts": [],
        "hint_cell": None,
        "moves": 0,
        "hints_used": 0,
        "checks_used": 0,
        "started_at": started_at,
        "elapsed_seconds": 0,
        "score": BASE_SCORE[difficulty],
        "solved_by_ai": False,
        "game_won": False,
        "win_message": "",
        "recorded_win": False,
    }


def initial_state():
    puzzle = get_puzzle("easy")
    return create_state(
        puzzle,
        "New easy puzzle loaded. Build momentum and chase a clean solve.",
        "Ask the AI for a hint when you want a safe next move.",
    )


def render_stats(state):
    difficulty = state["difficulty"]
    stats = STATS[difficulty]
    best_time = "--:--" if stats["best_time"] is None else format_time(stats["best_time"])
    best_score = "--" if stats["best_score"] is None else str(stats["best_score"])
    win_rate = 0 if stats["played"] == 0 else round((stats["won"] / stats["played"]) * 100)
    return f"""
    <div class="stats-grid">
      <div class="stat-pill">
        <span class="stat-label">Timer</span>
        <span class="stat-value">{format_time(state["elapsed_seconds"])}</span>
      </div>
      <div class="stat-pill">
        <span class="stat-label">Score</span>
        <span class="stat-value">{state["score"]}</span>
      </div>
      <div class="stat-pill">
        <span class="stat-label">Moves</span>
        <span class="stat-value">{state["moves"]}</span>
      </div>
      <div class="stat-pill">
        <span class="stat-label">Hints</span>
        <span class="stat-value">{state["hints_used"]}</span>
      </div>
    </div>
    <div class="card stat-card">
      <strong>{html.escape(difficulty.title())} Stats</strong>
      <div class="stat-list">
        <div><span>Games Played</span><strong>{stats["played"]}</strong></div>
        <div><span>Wins</span><strong>{stats["won"]}</strong></div>
        <div><span>Win Rate</span><strong>{win_rate}%</strong></div>
        <div><span>Best Time</span><strong>{best_time}</strong></div>
        <div><span>Best Score</span><strong>{best_score}</strong></div>
      </div>
    </div>
    """


def render_page(state):
    board = state["board"]
    original = state["original"]
    difficulty = state["difficulty"]
    status = html.escape(state["status"])
    hint_text = html.escape(state["hint"])
    status_class = state["status_class"]
    conflicts = {(item["row"], item["col"]) for item in state["conflicts"]}
    hint_cell = state["hint_cell"]

    cells = []
    for row in range(9):
        for col in range(9):
            value = board[row][col]
            given = original[row][col] != 0
            classes = ["cell"]
            wrap_classes = ["cell-wrap"]
            if col in (2, 5):
                wrap_classes.append("thick-right")
            if row in (2, 5):
                wrap_classes.append("thick-bottom")
            if given:
                classes.append("given")
            if (row, col) in conflicts:
                classes.append("conflict")
            if hint_cell == (row, col):
                classes.append("hint")
            readonly = "readonly" if given else ""
            display_value = "" if value == 0 else str(value)
            cells.append(
                f'<div class="{" ".join(wrap_classes)}">'
                f'<input class="{" ".join(classes)}" type="text" inputmode="numeric" maxlength="1" '
                f'name="cell_{row}_{col}" value="{html.escape(display_value)}" {readonly}>'
                f"</div>"
            )

    original_json = html.escape(json.dumps(original))
    board_json = html.escape(json.dumps(board))
    win_popup = ""
    if state["game_won"]:
        source_text = "using AI assistance." if state["solved_by_ai"] else "with your own solving flow."
        win_popup = f"""
        <div class="modal-backdrop" id="winModal">
          <div class="modal-card">
            <p class="modal-tag">Puzzle Complete</p>
            <h3>{html.escape(state["win_message"])}</h3>
            <p>You finished the {html.escape(difficulty)} board in {format_time(state["elapsed_seconds"])} and scored {state["score"]} points {source_text}</p>
            <div class="modal-actions">
              <form method="post" action="/" style="display: inline;">
                <input type="hidden" name="difficulty" value="{html.escape(difficulty)}">
                <input type="hidden" name="original_board" value="{original_json}">
                <input type="hidden" name="started_at" value="{state["started_at"]}">
                <input type="hidden" name="moves" value="{state["moves"]}">
                <input type="hidden" name="hints_used" value="{state["hints_used"]}">
                <input type="hidden" name="checks_used" value="{state["checks_used"]}">
                <input type="hidden" name="solved_by_ai" value="{1 if state["solved_by_ai"] else 0}">
                <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
                <button type="submit" name="action" value="new" class="modal-btn primary">Play Next Game</button>
              </form>
              <form method="post" action="/" style="display: inline;">
                <input type="hidden" name="difficulty" value="easy">
                <input type="hidden" name="original_board" value="{original_json}">
                <input type="hidden" name="started_at" value="{state["started_at"]}">
                <input type="hidden" name="moves" value="{state["moves"]}">
                <input type="hidden" name="hints_used" value="{state["hints_used"]}">
                <input type="hidden" name="checks_used" value="{state["checks_used"]}">
                <input type="hidden" name="solved_by_ai" value="0">
                <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
                <button type="submit" name="action" value="new" class="modal-btn secondary">Easy Puzzle</button>
              </form>
              <form method="post" action="/" style="display: inline;">
                <input type="hidden" name="difficulty" value="medium">
                <input type="hidden" name="original_board" value="{original_json}">
                <input type="hidden" name="started_at" value="{state["started_at"]}">
                <input type="hidden" name="moves" value="{state["moves"]}">
                <input type="hidden" name="hints_used" value="{state["hints_used"]}">
                <input type="hidden" name="checks_used" value="{state["checks_used"]}">
                <input type="hidden" name="solved_by_ai" value="0">
                <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
                <button type="submit" name="action" value="new" class="modal-btn secondary">Medium Puzzle</button>
              </form>
              <form method="post" action="/" style="display: inline;">
                <input type="hidden" name="difficulty" value="hard">
                <input type="hidden" name="original_board" value="{original_json}">
                <input type="hidden" name="started_at" value="{state["started_at"]}">
                <input type="hidden" name="moves" value="{state["moves"]}">
                <input type="hidden" name="hints_used" value="{state["hints_used"]}">
                <input type="hidden" name="checks_used" value="{state["checks_used"]}">
                <input type="hidden" name="solved_by_ai" value="0">
                <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
                <button type="submit" name="action" value="new" class="modal-btn secondary">Hard Puzzle</button>
              </form>
            </div>
          </div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Python Sudoku AI</title>
  <link rel="stylesheet" href="/styles.css">
</head>
<body>
  <div class="page">
    <div class="layout">
      <section class="panel board-panel">
        <div class="panel-top">
          <div>
            <p class="section-label">Game Board</p>
            <h2>Live Match</h2>
          </div>
          <form method="post" action="/" class="difficulty-form">
            <input type="hidden" name="difficulty" value="{html.escape(difficulty)}">
            <input type="hidden" name="original_board" value="{original_json}">
            <input type="hidden" name="started_at" value="{state["started_at"]}">
            <input type="hidden" name="moves" value="{state["moves"]}">
            <input type="hidden" name="hints_used" value="{state["hints_used"]}">
            <input type="hidden" name="checks_used" value="{state["checks_used"]}">
            <input type="hidden" name="solved_by_ai" value="{1 if state["solved_by_ai"] else 0}">
            <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
            <label for="difficulty">Difficulty</label>
            <select id="difficulty" name="new_difficulty">
              <option value="easy" {"selected" if difficulty == "easy" else ""}>Easy</option>
              <option value="medium" {"selected" if difficulty == "medium" else ""}>Medium</option>
              <option value="hard" {"selected" if difficulty == "hard" else ""}>Hard</option>
            </select>
            <button type="submit" name="action" value="new">New Puzzle</button>
          </form>
        </div>
        <form method="post" action="/" id="gameForm">
          <input type="hidden" name="difficulty" value="{html.escape(difficulty)}">
          <input type="hidden" name="original_board" value="{original_json}">
          <input type="hidden" name="started_at" value="{state["started_at"]}">
          <input type="hidden" name="moves" value="{state["moves"]}">
          <input type="hidden" name="hints_used" value="{state["hints_used"]}">
          <input type="hidden" name="checks_used" value="{state["checks_used"]}">
          <input type="hidden" name="solved_by_ai" value="{1 if state["solved_by_ai"] else 0}">
          <input type="hidden" name="recorded_win" value="{1 if state["recorded_win"] else 0}">
          <div class="board" id="gameBoard">{''.join(cells)}</div>
          <div class="toolbar">
            <button class="ghost" type="submit" name="action" value="check">Check</button>
            <button class="ghost" type="submit" name="action" value="hint">Hint</button>
            <button class="accent" type="submit" name="action" value="solve" id="solveBtn">Solve Puzzle</button>
            <button class="light" type="submit" name="action" value="reset">Reset</button>
          </div>
        </form>
      </section>
      <aside class="panel sidebar">
        {render_stats(state)}
        <div class="card">
          <strong>Board Status</strong>
          <p class="muted {status_class}">{status}</p>
        </div>
        <div class="card">
          <strong>Latest Hint</strong>
          <p class="muted">{hint_text}</p>
        </div>
        <div class="card">
          <strong>Quick Tips</strong>
          <p class="muted">
            • Click any number to highlight all instances<br>
            • Use Hint for AI suggestions<br>
            • Solve shows the complete puzzle<br>
            • Score depends on speed and strategy
          </p>
        </div>
      </aside>
    </div>
  </div>
  {win_popup}
  <script>
    // Real-time timer
    const startedAt = {state["started_at"]};
    const initialSeconds = {state["elapsed_seconds"]};
    
    function updateTimer() {{
      const now = Math.floor(Date.now() / 1000);
      const elapsed = initialSeconds + (now - startedAt);
      const minutes = Math.floor(elapsed / 60);
      const seconds = elapsed % 60;
      const timeStr = String(minutes).padStart(2, '0') + ':' + String(seconds).padStart(2, '0');
      
      const timerElement = document.querySelector('.stat-value');
      if (timerElement) {{
        const statPills = document.querySelectorAll('.stat-value');
        if (statPills.length > 0) {{
          statPills[0].textContent = timeStr;
        }}
      }}
    }}
    
    setInterval(updateTimer, 1000);
    updateTimer();
    
    // Number highlighting and validation functionality
    const board = JSON.parse('{board_json}');
    const gameBoard = document.getElementById('gameBoard');
    const cells = gameBoard.querySelectorAll('.cell');
    let selectedNumber = null;
    
    // Function to get cell position from index
    function getCellPosition(index) {{
      return {{ row: Math.floor(index / 9), col: index % 9 }};
    }}
    
    // Function to get index from row and col
    function getIndex(row, col) {{
      return row * 9 + col;
    }}
    
    // Function to check if a value conflicts in Sudoku
    function hasConflict(row, col, value) {{
      if (!value || value === '0' || value === '') return false;
      
      // Check row
      for (let c = 0; c < 9; c++) {{
        if (c !== col) {{
          const idx = getIndex(row, c);
          const cellValue = cells[idx].value;
          if (cellValue === value) return true;
        }}
      }}
      
      // Check column
      for (let r = 0; r < 9; r++) {{
        if (r !== row) {{
          const idx = getIndex(r, col);
          const cellValue = cells[idx].value;
          if (cellValue === value) return true;
        }}
      }}
      
      // Check 3x3 box
      const boxRowStart = Math.floor(row / 3) * 3;
      const boxColStart = Math.floor(col / 3) * 3;
      for (let r = boxRowStart; r < boxRowStart + 3; r++) {{
        for (let c = boxColStart; c < boxColStart + 3; c++) {{
          if ((r !== row || c !== col)) {{
            const idx = getIndex(r, c);
            const cellValue = cells[idx].value;
            if (cellValue === value) return true;
          }}
        }}
      }}
      
      return false;
    }}
    
    // Function to get all conflicting cells for a value
    function getConflictCells(row, col, value) {{
      const conflicts = [];
      if (!value || value === '0' || value === '') return conflicts;
      
      // Check row
      for (let c = 0; c < 9; c++) {{
        if (c !== col) {{
          const idx = getIndex(row, c);
          const cellValue = cells[idx].value;
          if (cellValue === value) {{
            conflicts.push(idx);
          }}
        }}
      }}
      
      // Check column
      for (let r = 0; r < 9; r++) {{
        if (r !== row) {{
          const idx = getIndex(r, col);
          const cellValue = cells[idx].value;
          if (cellValue === value) {{
            conflicts.push(idx);
          }}
        }}
      }}
      
      // Check 3x3 box
      const boxRowStart = Math.floor(row / 3) * 3;
      const boxColStart = Math.floor(col / 3) * 3;
      for (let r = boxRowStart; r < boxRowStart + 3; r++) {{
        for (let c = boxColStart; c < boxColStart + 3; c++) {{
          if ((r !== row || c !== col)) {{
            const idx = getIndex(r, c);
            const cellValue = cells[idx].value;
            if (cellValue === value) {{
              conflicts.push(idx);
            }}
          }}
        }}
      }}
      
      return [...new Set(conflicts)]; // Remove duplicates
    }}
    
    cells.forEach((cell, index) => {{
      cell.addEventListener('input', function() {{
        const pos = getCellPosition(index);
        const value = this.value;
        
        if (hasConflict(pos.row, pos.col, value)) {{
          this.classList.add('error');
          // Also highlight conflicting cells
          const conflictIndices = getConflictCells(pos.row, pos.col, value);
          cells.forEach((c, i) => {{
            if (conflictIndices.includes(i)) {{
              c.classList.add('error');
            }}
          }});
        }} else {{
          this.classList.remove('error');
          // Check if we need to clear errors from other cells
          cells.forEach(c => {{
            const cPos = getCellPosition(Array.from(cells).indexOf(c));
            if (!hasConflict(cPos.row, cPos.col, c.value)) {{
              c.classList.remove('error');
            }}
          }});
        }}
      }});
      
      cell.addEventListener('click', function() {{
        const value = this.value;
        if (value && value !== '0' && value !== '') {{
          selectedNumber = value;
          cells.forEach(c => c.classList.remove('highlighted'));
          cells.forEach((c, idx) => {{
            if (c.value === value) {{
              c.classList.add('highlighted');
            }}
          }});
        }} else {{
          selectedNumber = null;
          cells.forEach(c => c.classList.remove('highlighted'));
        }}
      }});
      
      cell.addEventListener('change', function() {{
        if (selectedNumber) {{
          cells.forEach((c, idx) => {{
            if (c.value === selectedNumber) {{
              c.classList.add('highlighted');
            }} else {{
              c.classList.remove('highlighted');
            }}
          }});
        }}
      }});
    }});
    
    // Clear highlighting when clicking outside
    document.addEventListener('click', function(e) {{
      if (e.target !== gameBoard && !gameBoard.contains(e.target)) {{
        selectedNumber = null;
        cells.forEach(c => c.classList.remove('highlighted'));
      }}
    }});
  </script>
</body>
</html>"""


class SudokuHandler(BaseHTTPRequestHandler):
    def send_html(self, content):
        body = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_css(self):
        with open("styles.css", "rb") as handle:
            body = handle.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/styles.css":
            self.send_css()
            return
        if parsed.path == "/api/puzzle":
            difficulty = parse_qs(parsed.query).get("difficulty", ["easy"])[0]
            self.send_json(get_puzzle(difficulty))
            return
        self.send_html(render_page(initial_state()))

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        form = parse_qs(raw_body)

        difficulty = form.get("difficulty", ["easy"])[0]
        action = form.get("action", ["check"])[0]
        board = parse_form_board(form)
        original = parse_json_board(form.get("original_board", [""])[0], board)
        started_at = parse_float(form, "started_at", time.time())
        moves = parse_int(form, "moves", 0)
        hints_used = parse_int(form, "hints_used", 0)
        checks_used = parse_int(form, "checks_used", 0)
        solved_by_ai = bool(parse_int(form, "solved_by_ai", 0))
        recorded_win = bool(parse_int(form, "recorded_win", 0))

        state = {
            "board": board,
            "original": original,
            "difficulty": difficulty,
            "status": "Board loaded.",
            "status_class": "",
            "hint": "Ask the AI for a hint when you want a safe next move.",
            "conflicts": [],
            "hint_cell": None,
            "moves": moves,
            "hints_used": hints_used,
            "checks_used": checks_used,
            "started_at": int(started_at),
            "elapsed_seconds": max(0, int(time.time() - started_at)),
            "score": 0,
            "solved_by_ai": solved_by_ai,
            "game_won": False,
            "win_message": "",
            "recorded_win": recorded_win,
        }

        if action == "new":
            next_difficulty = form.get("new_difficulty", [difficulty])[0]
            puzzle = get_puzzle(next_difficulty)
            state = create_state(
                puzzle,
                f"New {puzzle['difficulty']} puzzle loaded. Build momentum and chase a clean solve.",
                "Ask the AI for a hint when you want a safe next move.",
            )
        elif action == "reset":
            state["board"] = original
            state["status"] = "Board reset to the original puzzle."
            state["moves"] = 0
            state["hints_used"] = 0
            state["checks_used"] = 0
            state["started_at"] = int(time.time())
            state["elapsed_seconds"] = 0
            state["solved_by_ai"] = False
            state["recorded_win"] = False
        elif action == "check":
            state["checks_used"] += 1
            state["moves"] += 1
            conflicts = find_board_conflicts(board)
            state["conflicts"] = conflicts
            if conflicts:
                state["status"] = "Highlighted cells contain conflicts. Clean those up to protect your score."
                state["status_class"] = "status-error"
            elif is_solved(board):
                state["status"] = "Excellent work. The puzzle is solved."
                state["status_class"] = "status-success"
                state["game_won"] = True
                state["win_message"] = "You solved it."
            else:
                state["status"] = "The board is valid so far. You are still on pace."
                state["status_class"] = "status-success"
        elif action == "hint":
            state["hints_used"] += 1
            state["moves"] += 1
            result = get_hint(board)
            if result.get("ok"):
                state["hint"] = result["message"]
                state["hint_cell"] = (result["row"], result["col"])
                state["status"] = f"Hint ready: row {result['row'] + 1}, column {result['col'] + 1} should be {result['value']}."
                state["status_class"] = "status-success"
            else:
                state["hint"] = result["message"]
                state["status"] = "The AI could not produce a hint until the board issues are fixed."
                state["status_class"] = "status-error"
                state["conflicts"] = result.get("conflicts", [])
        elif action == "solve":
            state["moves"] += 1
            result = solve_board(board)
            if result["solved"]:
                state["board"] = result["board"]
                state["status"] = "Puzzle solved by the Python AI."
                state["status_class"] = "status-success"
                state["hint"] = "Every empty cell has been filled with a valid value."
                state["solved_by_ai"] = True
                state["game_won"] = True
                state["win_message"] = "AI solved the board."
            else:
                state["status"] = result["reason"]
                state["status_class"] = "status-error"
                state["conflicts"] = result.get("conflicts", [])

        state["score"] = compute_score(
            state["difficulty"],
            state["elapsed_seconds"],
            state["moves"],
            state["hints_used"],
            state["checks_used"],
            state["solved_by_ai"],
            state["game_won"],
        )

        if state["game_won"] and not state["recorded_win"]:
            update_stats(state["difficulty"], state["elapsed_seconds"], state["score"])
            state["recorded_win"] = True

        self.send_html(render_page(state))


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), SudokuHandler)
    print(f"Python Sudoku AI running at http://{HOST}:{PORT}")
    server.serve_forever()
