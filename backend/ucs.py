from heapq import heappop, heappush
from itertools import count
from time import perf_counter

from .bfs import Board, SearchResult, build_path, neighbors, parity

MOVE_COST = {"Lên": 1, "Xuống": 1, "Trái": 2, "Phải": 2}


def solve(start: Board, goal: Board) -> SearchResult:
    started = perf_counter()
    if parity(start) != parity(goal):
        return SearchResult([], [], (perf_counter() - started) * 1000, [])

    order = count()
    # Hàng đợi ưu tiên thay cho sort frontier ở mỗi vòng trong notebook.
    frontier = [(0, next(order), start, 0)]
    pending = {start: 0}
    explored = set()
    parents = {start: (None, "Bắt đầu")}
    trace = []
    costs = []
    path = []

    while frontier:
        cost, _, board, depth = heappop(frontier)
        if pending.get(board) != cost:
            continue
        del pending[board]
        explored.add(board)
        added = 0

        if board != goal:
            for child, direction in neighbors(board):
                new_cost = cost + MOVE_COST[direction]
                if child in explored or new_cost >= pending.get(child, float("inf")):
                    continue

                if child not in pending:
                    added += 1
                pending[child] = new_cost
                parents[child] = (board, direction)
                heappush(frontier, (new_cost, next(order), child, depth + 1))

        trace.append((board, depth, len(pending), added))
        costs.append(cost)
        if board == goal:
            path = build_path(board, parents)
            break

    return SearchResult(path, trace, (perf_counter() - started) * 1000, costs)
