"""Alpha-Beta Pruning
=> robot (MAX) muốn tới cây C2, đối thủ (MIN) muốn chặn robot

1. ý tưởng: giống Minimax, MAX chọn điểm cao nhất, MIN chọn điểm thấp nhất
   ví dụ MAX đã có nước đi đảm bảo ít nhất 5 điểm (alpha = 5)
   nếu ở nhánh khác MIN có thể khiến MAX chỉ được tối đa 3 điểm (beta = 3) thì bỏ qua phần còn lại của nhánh đó

2. các bước thực hiện:
   B1: khởi tạo alpha = -inf, beta = inf và gọi MAX_VALUE hoặc MIN_VALUE theo lượt
   B2: nếu đã thắng, thua, hết độ sâu hoặc hết nước đi thì trả về điểm của trạng thái hiện tại
   B3: thử từng nước đi hợp lệ, đổi lượt và giảm depth đi 1
   B4: ở lượt MAX lấy điểm lớn nhất và cập nhật alpha, ở lượt MIN lấy điểm nhỏ nhất và cập nhật beta
   B5: nếu alpha >= beta thì bỏ qua các nước đi còn lại của node đang xét
   B6: trả về nước đi tốt nhất, điểm và số node đã duyệt
"""
from math import inf

def ALPHA_BETA_SEARCH(problem, state, max_depth=4, is_max=True):
  nodes = 0

  def MAX_VALUE(state, depth, alpha, beta):
    nonlocal nodes
    nodes += 1
    if problem.is_terminal(state) or depth <= 0:
      return problem.evaluate(state), None
    actions = problem.actions(state, True)
    if not actions:
      return problem.evaluate(state), None
    v, move = -inf, None
    for action in actions:
      child = problem.result(state, action, True)
      score, _ = MIN_VALUE(child, depth - 1, alpha, beta)
      if score > v:
        v, move = score, action
        alpha = max(alpha, v)
      # MIN đã có cách giữ điểm ở beta hoặc thấp hơn
      if v >= beta:
        break
    return v, move

  def MIN_VALUE(state, depth, alpha, beta):
    nonlocal nodes
    nodes += 1
    if problem.is_terminal(state) or depth <= 0:
      return problem.evaluate(state), None
    actions = problem.actions(state, False)
    if not actions:
      return problem.evaluate(state), None
    v, move = inf, None
    for action in actions:
      child = problem.result(state, action, False)
      score, _ = MAX_VALUE(child, depth - 1, alpha, beta)
      if score < v:
        v, move = score, action
        beta = min(beta, v)
      # MAX đã có cách đạt ít nhất alpha điểm
      if v <= alpha:
        break
    return v, move

  search = MAX_VALUE if is_max else MIN_VALUE
  value, move = search(state, max_depth, -inf, inf)
  return move, value, nodes

if __name__ == '__main__':
  from core import AdversarialFarmProblem
  from core.presets import preset_adversarial

  farm = preset_adversarial()
  goal = next(p['pos'] for p in farm.plants if p['id'] == 'C2')
  problem = AdversarialFarmProblem(farm, farm.robots[0]['pos'], farm.enemy, goal)
  action, value, nodes = ALPHA_BETA_SEARCH(problem, problem.initial_state)
  print(f'Alpha-Beta: action={action} | value={value} | nodes={nodes}')
