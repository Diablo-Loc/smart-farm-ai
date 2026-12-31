"""Uniform-Cost Search (UCS)

1. Ý tưởng: Tương tự Dijkstra, dùng f(n) = g(n).
  Ưu tiên node có tổng chi phí từ điểm xuất phát nhỏ nhất.

2. Các bước thực hiện:
   B1: khởi tạo initial node và cho g=0, đưa node vào frontier và reached.
   B2: Lấy node có g nhỏ nhất ra khỏi frontier.
   B3: Nếu node là goal thì trả về solution.
   B4: mở rộng node và tính g(child) = g(parent) + step_cost (tổng chi phí tới node cha + chi phí bước đi tới node con)
   B5: Nếu state chưa có trong reached hoặc tìm được đường rẻ hơn, cập nhật reached và thêm child vào frontier.
   B6. Lặp lại B2 cho đến khi tìm được goal hoặc frontier rỗng thì trả về failure.
"""
from core.models import Node, expand, solution

def UCS(problem):
  node = Node(problem.initial_state)
  frontier = [node]
  reached = {node.state: node}
  explored = {}
  while frontier:
    # sắp xếp frontier theo g(n) tăng dần như Priority Queue
    frontier.sort(key=lambda n: n.path_cost)
    node = frontier.pop(0)

    # check goal
    if problem.is_goal(node.state):
      states, actions, cost = solution(node)
      return states, actions, list(explored), cost
    explored[node.state] = True

    # mở rộng node (thêm state mới hoặc cập nhật nếu tìm được đường có chi phí thấp hơn)
    for child in expand(problem, node):
      s = child.state
      if s not in reached or child.path_cost < reached[s].path_cost:
        reached[s] = child
        frontier.append(child)

  return None

if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  problem = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  _, actions, explored, cost = UCS(problem)
  print(f'UCS: {len(actions)} steps | cost={cost} | explored={len(explored)}')
