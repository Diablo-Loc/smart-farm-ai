"""A* Search

1. Ý tưởng: A* dùng f(n) = g(n) + h(n) để chọn node có f nhỏ nhất.
   g(n) là tổng chi phí từ điểm xuất phát tới node n.
   h(n) ước lượng chi phí tới đích bằng khoảng cách Manhattan (độ lệch hàng + độ lệch cột).

2. Các bước thực hiện:
   B1: Khởi tạo node đầu với g = 0, f = h, đưa vào frontier và reached.
   B2: Lấy node có f nhỏ nhất ra khỏi frontier.
   B3: Nếu state của node là goal thì trả về solution.
   B4: Mở rộng node, tính g(child) = g(parent) + step_cost.
   B5: Nếu state mới hoặc g nhỏ hơn trước, tính f cho child, cập nhật reached và thêm child vào frontier.
   B6: Lặp lại từ B2. Nếu frontier rỗng thì trả về None.
"""
from core.models import Node, expand, solution

def A_STAR(problem):
  node = Node(problem.initial_state)
  node.f = problem.h(node.state)
  frontier = [node]
  reached = {node.state: node}
  explored = {}
  while frontier:
    # Sắp xếp theo f(n) tăng dần, nếu bằng nhau thì lấy node vào trước.
    frontier.sort(key=lambda n: n.f)
    node = frontier.pop(0)

    if problem.is_goal(node.state):
      states, actions, cost = solution(node)
      return states, actions, list(explored), cost
    explored[node.state] = True

    # Các đường tới cùng một state có cùng h nên chỉ cần so sánh g.
    for child in expand(problem, node):
      s = child.state
      if s not in reached or child.path_cost < reached[s].path_cost:
        child.f = child.path_cost + problem.h(s)
        reached[s] = child
        frontier.append(child)
  return None

if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  problem = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  _, actions, explored, cost = A_STAR(problem)
  print(f'A*: {len(actions)} steps | cost={cost} | explored={len(explored)}')
