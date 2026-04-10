# AI Sudoku Solver Game

An interactive Sudoku project built in Python. Players can solve the puzzle manually, validate progress, ask for hints, or let the AI solve the board using a backtracking algorithm.

## Features

- Play Sudoku on a responsive 9x9 board
- Load `easy`, `medium`, and `hard` built-in puzzles
- Validate the board and highlight conflicting cells
- Ask the AI for the next recommended move
- Solve the entire board instantly with backtracking
- Reset the puzzle to its original state

## Tech Stack

- Backend: Python standard-library HTTP server
- AI Logic: Python backtracking with candidate pruning
- UI: Server-rendered HTML and CSS

## Project Structure

```text
ai_pro/
|-- server.py
|-- styles.css
|-- sudoku_ai.py
`-- README.md
```

## Run Locally

```bash
cd C:\Users\dell\Documents\ai_pro
python server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Files

- [server.py](C:\Users\dell\Documents\ai_pro\server.py)
- [sudoku_ai.py](C:\Users\dell\Documents\ai_pro\sudoku_ai.py)
- [styles.css](C:\Users\dell\Documents\ai_pro\styles.css)

## AI Approach

The solver uses a backtracking algorithm:

1. Find the next empty cell.
2. Compute valid candidates for that cell.
3. Try each candidate recursively.
4. Backtrack when a candidate leads to an invalid state.
5. Return the solved board when all cells are filled.

The hint system first looks for single-candidate cells. If none exist, it solves the board in memory and recommends a correct move with an explanation.

## Future Improvements

- Timer, streaks, and score tracking
- User-uploaded puzzles
- More human-style solving strategies
- Persistent puzzle history
