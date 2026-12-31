"""Nhóm 3 (Local Search): Steepest-Ascent Hill Climbing bám sát mã giả AIMA."""

from core.models import Node, expand, solution


def HILL_CLIMBING(problem):
  """Leo đồi dốc nhất: luôn chuyển sang lân cận có VALUE(s) lớn nhất cho đến khi đạt cực đại."""
  current = Node(problem.initial_state)
  while True:
    successors = expand(problem, current)
    if not successors:
      return solution(current)

    # Chọn trạng thái lân cận có hàm mục tiêu VALUE(s) cao nhất
    neighbor = successors[0]
    for item in successors:
      if problem.value(item.state) > problem.value(neighbor.state):
        neighbor = item

    # Không còn lân cận nào tốt hơn hiện tại -> dừng tại đỉnh (cực đại cục bộ / toàn cục)
    if problem.value(neighbor.state) <= problem.value(current.state):
      return solution(current)
    current = neighbor


if __name__ == '__main__':
  from core import OrderProblem
  from core.presets import preset_local_search

  farm = preset_local_search()
  prob = OrderProblem(farm, farm.robots[0]['pos'], farm.get_pending_plants())
  states, actions, cost = HILL_CLIMBING(prob)
  init_order = prob.initial_state
  best_order = states[-1]
  print(f'Before: {init_order} | route_cost={prob.route_cost(init_order)} | value={prob.value(init_order)}')
  print(f'After : {best_order} | route_cost={prob.route_cost(best_order)} | value={prob.value(best_order)}')
  print(f'Swaps : {actions} ({cost} iterations)')
