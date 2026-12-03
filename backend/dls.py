from time import perf_counter

from .bfs import Board, SearchResult, neighbors, parity

MAX_DEPTH = 31


def solve(start: Board, goal: Board, limit: int) -> SearchResult:
    if not 0 <= limit <= MAX_DEPTH:
        raise ValueError(f"Độ sâu phải từ 0 đến {MAX_DEPTH}.")

    started = perf_counter()
    trace = []
    actions = []
    path = []
    best_remaining = {}

    def visit(board, remaining, direction):
        if board == goal:
            status = "Success"
        elif remaining == 0:
            status = "Cutoff"
        elif best_remaining.get(board, -1) >= remaining:
            status = "Đã xét"
        else:
            status = "Mở rộng"

        trace.append((board, limit - remaining, 0, 0))
        actions.append((direction, status))
        if status == "Success":
            path.append((board, direction))
            return "Success"
        if status == "Cutoff":
            return "Cutoff"
        if status == "Đã xét":
            return "Failure"

        # Chỉ bỏ qua nếu lần trước có ít nhất cùng ngân sách độ sâu.
        best_remaining[board] = remaining
        cutoff = False
        for child, move in neighbors(board):
            result = visit(child, remaining - 1, move)
            if result == "Success":
                path.append((board, direction))
                return "Success"
            cutoff |= result == "Cutoff"
        return "Cutoff" if cutoff else "Failure"

    result = visit(start, limit, "Bắt đầu") if parity(start) == parity(goal) else "Failure"
    path.reverse()
    return SearchResult(path, trace, (perf_counter() - started) * 1000,
                        trace_actions=actions, cutoff=result == "Cutoff")
