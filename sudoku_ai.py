from __future__ import annotations

from copy import deepcopy
from random import choice

GRID_SIZE = 9
BOX_SIZE = 3

PUZZLES = {
    "easy": [
        [
            [5, 3, 0, 0, 7, 0, 0, 0, 0],
            [6, 0, 0, 1, 9, 5, 0, 0, 0],
            [0, 9, 8, 0, 0, 0, 0, 6, 0],
            [8, 0, 0, 0, 6, 0, 0, 0, 3],
            [4, 0, 0, 8, 0, 3, 0, 0, 1],
            [7, 0, 0, 0, 2, 0, 0, 0, 6],
            [0, 6, 0, 0, 0, 0, 2, 8, 0],
            [0, 0, 0, 4, 1, 9, 0, 0, 5],
            [0, 0, 0, 0, 8, 0, 0, 7, 9],
        ],
        [
            [0, 2, 0, 6, 0, 8, 0, 0, 0],
            [5, 8, 0, 0, 0, 9, 7, 0, 0],
            [0, 0, 0, 0, 4, 0, 0, 0, 0],
            [3, 7, 0, 0, 0, 0, 5, 0, 0],
            [6, 0, 0, 0, 0, 0, 0, 0, 4],
            [0, 0, 8, 0, 0, 0, 0, 1, 3],
            [0, 0, 0, 0, 2, 0, 0, 0, 0],
            [0, 0, 9, 8, 0, 0, 0, 3, 6],
            [0, 0, 0, 3, 0, 6, 0, 9, 0],
        ],
    ],
    "medium": [
        [
            [0, 0, 0, 2, 6, 0, 7, 0, 1],
            [6, 8, 0, 0, 7, 0, 0, 9, 0],
            [1, 9, 0, 0, 0, 4, 5, 0, 0],
            [8, 2, 0, 1, 0, 0, 0, 4, 0],
            [0, 0, 4, 6, 0, 2, 9, 0, 0],
            [0, 5, 0, 0, 0, 3, 0, 2, 8],
            [0, 0, 9, 3, 0, 0, 0, 7, 4],
            [0, 4, 0, 0, 5, 0, 0, 3, 6],
            [7, 0, 3, 0, 1, 8, 0, 0, 0],
        ],
        [
            [0, 0, 5, 3, 0, 0, 0, 0, 0],
            [8, 0, 0, 0, 0, 0, 0, 2, 0],
            [0, 7, 0, 0, 1, 0, 5, 0, 0],
            [4, 0, 0, 0, 0, 5, 3, 0, 0],
            [0, 1, 0, 0, 7, 0, 0, 0, 6],
            [0, 0, 3, 2, 0, 0, 0, 8, 0],
            [0, 6, 0, 5, 0, 0, 0, 0, 9],
            [0, 0, 4, 0, 0, 0, 0, 3, 0],
            [0, 0, 0, 0, 0, 9, 7, 0, 0],
        ],
    ],
    "hard": [
        [
            [0, 0, 0, 0, 0, 0, 0, 1, 2],
            [0, 0, 0, 0, 0, 7, 0, 0, 0],
            [0, 0, 1, 0, 9, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 4, 0, 0],
            [0, 6, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 9, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 5, 0, 0, 0, 0, 0],
            [0, 0, 0, 1, 0, 0, 0, 0, 0],
            [3, 0, 0, 0, 0, 0, 0, 0, 0],
        ],
        [
            [0, 0, 0, 0, 0, 0, 2, 0, 0],
            [0, 8, 0, 0, 0, 7, 0, 9, 0],
            [6, 0, 2, 0, 0, 0, 5, 0, 0],
            [0, 7, 0, 0, 6, 0, 0, 0, 0],
            [0, 0, 0, 9, 0, 1, 0, 0, 0],
            [0, 0, 0, 0, 2, 0, 0, 4, 0],
            [0, 0, 5, 0, 0, 0, 6, 0, 3],
            [0, 9, 0, 4, 0, 0, 0, 7, 0],
            [0, 0, 6, 0, 0, 0, 0, 0, 0],
        ],
    ],
}


def clone_board(board):
    return deepcopy(board)


def normalize_board(board):
    if not isinstance(board, list) or len(board) != GRID_SIZE:
        raise ValueError("Board must be a 9x9 grid.")
    normalized = []
    for row in board:
        if not isinstance(row, list) or len(row) != GRID_SIZE:
            raise ValueError("Board must be a 9x9 grid.")
        normalized_row = []
        for value in row:
            number = int(value)
            if number < 0 or number > 9:
                raise ValueError("Board values must be between 0 and 9.")
            normalized_row.append(number)
        normalized.append(normalized_row)
    return normalized


def is_placement_valid(board, row, col, value):
    for index in range(GRID_SIZE):
        if index != col and board[row][index] == value:
            return False
        if index != row and board[index][col] == value:
            return False

    box_row_start = (row // BOX_SIZE) * BOX_SIZE
    box_col_start = (col // BOX_SIZE) * BOX_SIZE
    for r in range(box_row_start, box_row_start + BOX_SIZE):
        for c in range(box_col_start, box_col_start + BOX_SIZE):
            if (r != row or c != col) and board[r][c] == value:
                return False
    return True


def get_candidates(board, row, col):
    if board[row][col] != 0:
        return []
    return [value for value in range(1, 10) if is_placement_valid(board, row, col, value)]


def find_board_conflicts(board):
    conflicts = []
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            value = board[row][col]
            if value == 0:
                continue
            if not is_placement_valid(board, row, col, value):
                conflicts.append({"row": row, "col": col, "value": value})
    return conflicts


def find_best_empty_cell(board):
    best_cell = None
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            if board[row][col] != 0:
                continue
            candidates = get_candidates(board, row, col)
            if len(candidates) == 0:
                return {"row": row, "col": col, "candidates": candidates}
            if best_cell is None or len(candidates) < len(best_cell["candidates"]):
                best_cell = {"row": row, "col": col, "candidates": candidates}
    return best_cell


def solve_recursive(board):
    next_cell = find_best_empty_cell(board)
    if next_cell is None:
        return True

    row = next_cell["row"]
    col = next_cell["col"]
    for candidate in next_cell["candidates"]:
        board[row][col] = candidate
        if solve_recursive(board):
            return True
        board[row][col] = 0
    return False


def solve_board(board):
    working_board = clone_board(board)
    conflicts = find_board_conflicts(working_board)
    if conflicts:
        return {"solved": False, "reason": "Board contains conflicts.", "conflicts": conflicts}

    solved = solve_recursive(working_board)
    return {
        "solved": solved,
        "board": working_board if solved else None,
        "reason": None if solved else "No valid solution exists for this board.",
    }


def get_hint(board):
    conflicts = find_board_conflicts(board)
    if conflicts:
        first = conflicts[0]
        return {
            "ok": False,
            "type": "conflict",
            "message": f"There is a conflict at row {first['row'] + 1}, column {first['col'] + 1}. Fix that cell first.",
            "conflicts": conflicts,
        }

    best_hint = None
    solved_reference = None
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            if board[row][col] != 0:
                continue
            candidates = get_candidates(board, row, col)
            if len(candidates) == 0:
                return {
                    "ok": False,
                    "type": "dead-end",
                    "message": f"Cell at row {row + 1}, column {col + 1} has no valid candidates.",
                }
            if len(candidates) == 1:
                value = candidates[0]
                return {
                    "ok": True,
                    "row": row,
                    "col": col,
                    "value": value,
                    "type": "single-candidate",
                    "message": f"Only {value} fits in row {row + 1}, column {col + 1}.",
                    "candidates": candidates,
                }
            if best_hint is None or len(candidates) < len(best_hint["candidates"]):
                if solved_reference is None:
                    solved_reference = solve_board(board)
                    if not solved_reference["solved"]:
                        return {"ok": False, "type": "unsolved", "message": solved_reference["reason"]}
                best_hint = {
                    "ok": True,
                    "row": row,
                    "col": col,
                    "value": solved_reference["board"][row][col],
                    "type": "guided",
                    "message": (
                        f"Try {solved_reference['board'][row][col]} in row {row + 1}, column {col + 1}. "
                        f"Candidates here: {', '.join(str(item) for item in candidates)}."
                    ),
                    "candidates": candidates,
                }
    if best_hint is None:
        return {"ok": False, "type": "complete", "message": "The board is already complete."}
    return best_hint


def is_solved(board):
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            value = board[row][col]
            if value == 0 or not is_placement_valid(board, row, col, value):
                return False
    return True


def get_puzzle(difficulty="easy"):
    level = difficulty if difficulty in PUZZLES else "easy"
    return {"difficulty": level, "board": clone_board(choice(PUZZLES[level]))}
