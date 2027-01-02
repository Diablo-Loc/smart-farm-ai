"""Nhóm 6 (Adversarial Search): Expectiminimax / Expectimax bám sát mã giả học trên lớp.

Gồm đầy đủ 3 lớp nút theo mã giả:
- MAX_VALUE   : Robot R1 chọn hành động tối đa hóa giá trị kỳ vọng.
- MIN_VALUE   : Tác nhân cản MIN chọn hành động tối thiểu hóa giá trị kỳ vọng.
- CHANCE_VALUE: Nút xác suất môi trường nông trại (80% bước thành công, 20% trượt đất ẩm đứng yên).
"""

import math


def CHANCE_OUTCOMES(prev_state, next_state):
  """Trả về danh sách (xác_suất, trạng_thái_kết_quả) cho nút ngẫu nhiên trên nền đất nông trại."""
  return [(0.8, next_state), (0.2, prev_state)]


def MAX_VALUE(problem, state, depth, counter):
  """Nút MAX: trả về giá trị kỳ vọng lớn nhất trong các hành động hợp lệ của robot."""
  counter[0] += 1
  if problem.is_terminal(state) or depth == 0:
    return problem.evaluate(state)

  v = -math.inf
  for a in problem.actions(state, True):
    nxt = problem.result(state, a, True)
    v = max(v, CHANCE_VALUE(problem, state, nxt, depth - 1, False, counter))
  return v


def MIN_VALUE(problem, state, depth, counter):
  """Nút MIN: trả về giá trị kỳ vọng nhỏ nhất trong các hành động hợp lệ của tác nhân cản."""
  counter[0] += 1
  if problem.is_terminal(state) or depth == 0:
    return problem.evaluate(state)

  v = math.inf
  for a in problem.actions(state, False):
    nxt = problem.result(state, a, False)
    v = min(v, CHANCE_VALUE(problem, state, nxt, depth - 1, True, counter))
  return v


def CHANCE_VALUE(problem, prev_state, next_state, depth, next_is_max, counter):
  """Nút CHANCE: tính tổng giá trị kỳ vọng có trọng số xác suất theo NEXT-PLAYER."""
  v = 0.0
  for p, outcome in CHANCE_OUTCOMES(prev_state, next_state):
    if next_is_max:
      v += p * MAX_VALUE(problem, outcome, depth, counter)
    else:
      v += p * MIN_VALUE(problem, outcome, depth, counter)
  return v


def EXPECTIMAX_SEARCH(problem, state, max_depth=4, is_max=True):
  """Expectiminimax-Search: chọn hành động tối ưu theo giá trị kỳ vọng ở độ sâu `max_depth`."""
  counter = [0]
  actions = problem.actions(state, is_max)
  if not actions or problem.is_terminal(state):
    return None, problem.evaluate(state), 1

  best_action = actions[0]
  best_val = -math.inf if is_max else math.inf
  for a in actions:
    nxt = problem.result(state, a, is_max)
    val = CHANCE_VALUE(problem, state, nxt, max_depth - 1, not is_max, counter)
    if (is_max and val > best_val) or (not is_max and val < best_val):
      best_val, best_action = val, a

  return best_action, round(best_val, 2), counter[0]


if __name__ == '__main__':
  from core import AdversarialFarmProblem
  from core.presets import preset_adversarial

  farm = preset_adversarial()
  goal = next(p['pos'] for p in farm.plants if p['id'] == 'C2')
  prob = AdversarialFarmProblem(farm, farm.robots[0]['pos'], farm.enemy, goal)
  action, val, nodes = EXPECTIMAX_SEARCH(prob, prob.initial_state, max_depth=4, is_max=True)
  print(f'Expectimax (depth=4): action={action} | expected_val={val} | nodes={nodes}')
