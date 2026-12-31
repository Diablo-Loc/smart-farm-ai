"""Greedy Best-First Search (GBFS) — Nhóm 2: Informed Search (AIMA 3.5.1).

Best-First Search với hàm đánh giá f(n) = h(n): luôn mở rộng nút "trông có vẻ"
gần đích nhất theo heuristic Manhattan của problem.h(state).
Không đảm bảo tối ưu (bỏ qua g(n)), nhưng thường loang ít ô hơn BFS/UCS.
"""
from core.models import Node, child_node, solution


def GBFS(problem):
  node = Node(problem.initial_state)
  node.f = problem.h(node.state)
  frontier = [node]  # Hàng đợi ưu tiên dạng list thường, lấy nút có f nhỏ nhất
  explored = {}

  while frontier:
    node = min(frontier, key=lambda n: n.f)  # Hòa f thì lấy nút vào trước (FIFO)
    frontier.remove(node)
    explored[node.state] = True
    # Best-First kiểm tra đích khi LẤY nút ra khỏi frontier
    if problem.is_goal(node.state):
      states, actions, cost = solution(node)
      return states, actions, list(explored), cost

    for action in problem.actions(node.state):
      child = child_node(problem, node, action)
      child.f = problem.h(child.state)
      # f chỉ phụ thuộc state nên không cần thay thế nút trùng trong frontier
      if child.state not in explored and child not in frontier:
        frontier.append(child)
  return None


if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  prob = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  states, actions, visited, cost = GBFS(prob)
  print(f'GBFS: {len(actions)} steps | cost={cost} | explored={len(visited)}')
