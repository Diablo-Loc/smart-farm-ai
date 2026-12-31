"""Nhóm 2 (Informed Search): Recursive Best-First Search (RBFS) bám sát mã giả AIMA."""

import math

from core.models import Node, expand, solution


def Recursive_RBFS(problem, node, f_limit, path, explored):
  """Hàm đệ quy RBFS: luôn mở nút có f nhỏ nhất và ghi nhớ ngưỡng f tốt thứ hai (alternative)."""
  explored[node.state] = True

  if problem.is_goal(node.state):
    states, actions, cost = solution(node)
    return (states, actions, list(explored), cost), node.f

  # Loại các trạng thái đã nằm trên cùng nhánh hiện tại để tránh lặp vô hạn trên lưới 2D
  successors = [s for s in expand(problem, node) if s.state not in path]
  if not successors:
    return 'failure', math.inf

  # Kế thừa f từ cha để đảm bảo f không giảm khi lùi rồi quay lại nhánh cũ
  for s in successors:
    s.f = max(s.path_cost + problem.h(s.state), node.f)

  while True:
    successors.sort(key=lambda s: s.f)
    best = successors[0]
    if best.f > f_limit:
      return 'failure', best.f
    alternative = successors[1].f if len(successors) > 1 else math.inf
    result, best.f = Recursive_RBFS(
        problem, best, min(f_limit, alternative), path | {best.state}, explored
    )
    if result != 'failure':
      return result, best.f


def RBFS(problem):
  """Recursive Best-First Search: tối ưu như A* nhưng chỉ tốn bộ nhớ tuyến tính O(bd)."""
  node = Node(problem.initial_state)
  node.f = problem.h(node.state)
  result, _ = Recursive_RBFS(problem, node, math.inf, {node.state}, {})
  if result == 'failure':
    return None
  return result


if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  prob = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  res = RBFS(prob)
  if res:
    states, actions, visited, cost = res
    print(f'RBFS -> C2: {len(actions)} steps | cost={cost} | explored={len(visited)}')
    print('Actions:', ' -> '.join(actions))
  else:
    print('RBFS: No path found.')
