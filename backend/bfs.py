from collections import deque
from dataclasses import dataclass
from time import perf_counter

Board = tuple[int, ...]
GOAL = tuple(range(1, 9)) + (0,)
EXAMPLE = (1, 2, 3, 4, 0, 6, 7, 5, 8)


@dataclass
class SearchResult:
    path: list[tuple[Board, str]]
    trace: list[tuple[Board, int, int, int]]
    milliseconds: float
    trace_costs: list[int] | None = None
    trace_actions: list[tuple[str, str]] | None = None
    cutoff: bool = False


def build_path(board, parents):
    path = []
    while board is not None:
        parent, direction = parents[board]
        path.append((board, direction))
        board = parent
    return path[::-1]


def neighbors(board):
    hole = board.index(0)
    row, column = divmod(hole, 3)

    for dr, dc, direction in ((-1, 0, "Lên"), (1, 0, "Xuống"),
                              (0, -1, "Trái"), (0, 1, "Phải")):
        if 0 <= row + dr < 3 and 0 <= column + dc < 3:
            target = hole + 3 * dr + dc
            state = list(board)
            state[hole], state[target] = state[target], state[hole]
            yield tuple(state), direction


def parity(board):
    tiles = [tile for tile in board if tile]
    return sum(a > b for i, a in enumerate(tiles) for b in tiles[i + 1:]) % 2


def solve(start: Board, goal: Board) -> SearchResult:
    started = perf_counter()
    trace = []
    path = []

    if start == goal:
        return SearchResult([(start, "Bắt đầu")], trace,
                            (perf_counter() - started) * 1000)

    if parity(start) == parity(goal):
        frontier = deque([(start, 0)])
        # Nút đã có cha nằm trong frontier hoặc đã được lấy ra để xét.
        parents = {start: (None, "Bắt đầu")}

        while frontier:
            board, depth = frontier.popleft()
            added = 0

            for child, direction in neighbors(board):
                if child in parents:
                    continue

                parents[child] = (board, direction)
                if child != goal:
                    frontier.append((child, depth + 1))
                    added += 1

                if child == goal:
                    path = build_path(child, parents)
                    break

            trace.append((board, depth, len(frontier), added))
            if path:
                break

    return SearchResult(path, trace, (perf_counter() - started) * 1000)
