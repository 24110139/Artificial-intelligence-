from time import perf_counter

from .bfs import Board, SearchResult, build_path, neighbors, parity


def solve(start: Board, goal: Board) -> SearchResult:
    started = perf_counter()
    trace = []
    path = []

    if start == goal:
        return SearchResult([(start, "Bắt đầu")], trace,
                            (perf_counter() - started) * 1000)
    if parity(start) != parity(goal):
        return SearchResult(path, trace, (perf_counter() - started) * 1000)

    frontier = [(start, 0)]
    # Ghi cha ngay khi đưa vào stack để tránh gặp lại cùng trạng thái.
    parents = {start: (None, "Bắt đầu")}

    while frontier:
        # Stack LIFO: lấy nút được thêm gần nhất.
        board, depth = frontier.pop()
        added = 0

        for child, direction in neighbors(board):
            if child in parents:
                continue

            parents[child] = (board, direction)
            frontier.append((child, depth + 1))
            added += 1

            if child == goal:
                path = build_path(child, parents)
                break

        trace.append((board, depth, len(frontier), added))
        if path:
            break

    return SearchResult(path, trace, (perf_counter() - started) * 1000)
