"""Nhóm 5 (Complex Environment): AND-OR Graph Search bám sát mã giả AIMA (Fig. 4.11).

Lập kế hoạch điều kiện (Conditional Plan) cho môi trường thời tiết bất định
(ComplexCareProblem): khi robot chăm 1 ô khô, trời có thể mưa làm ẩm thêm ô khô khác.
"""


def AND_OR_SEARCH(problem):
  """Hàm khởi chạy AND-OR Search từ trạng thái ban đầu với path rỗng."""
  return OR_SEARCH(problem.initial_state, problem, [])


def OR_SEARCH(state, problem, path):
  """Nút OR (lượt robot chọn 1 hành động): trả về [action, plan] hoặc 'failure'."""
  if problem.is_goal(state):
    return []

  if state in path:
    return 'failure'

  for action in problem.actions(state):
    plan = AND_SEARCH(problem.results(state, action), problem, path + [state])
    if plan != 'failure':
      return [action, plan]

  return 'failure'


def AND_SEARCH(states, problem, path):
  """Nút AND (môi trường bất định): phải tìm được kế hoạch giải cho MỌI kết quả có thể."""
  conditional_plan = {}

  for state in states:
    plan = OR_SEARCH(state, problem, path)
    if plan == 'failure':
      return 'failure'
    conditional_plan[state] = plan

  return conditional_plan


if __name__ == '__main__':
  from core import ComplexCareProblem
  from core.presets import preset_complex

  farm = preset_complex()
  prob = ComplexCareProblem(farm.complex_zone)
  plan = AND_OR_SEARCH(prob)
  print('AND-OR Conditional Plan:')
  print(' ', plan)
