"""Simulated Annealing (SA)

1. Ý tưởng: Thử đổi chỗ 2 cây để tìm thứ tự chăm tốt hơn. Nhiệt độ T càng cao thì càng dễ nhận bước đi kém hơn.
   T được tính theo công thức đề cho. Trong Farm, mặc định T = max(0, 10 - 0.1 * t), với t là số thứ tự vòng lặp.

2. Các bước thực hiện:
   B1: Gán thứ tự ban đầu cho current, bắt đầu với t = 1.
   B2: Tính T = schedule(t). Nếu T <= 0 hoặc hết cặp cây để đổi thì trả về current.
   B3: Đổi chỗ ngẫu nhiên 2 cây để tạo neighbor.
   B4: Tính delta = value(current) - value(neighbor). Nếu delta <= 0 thì nhận neighbor luôn.
   B5: Nếu delta > 0 thì tính ngưỡng chấp nhận threshold = e^(-delta/T). Chỉ nhận neighbor khi random() < threshold.
   B6: Dù nhận hay giữ thứ tự cũ, tăng t lên 1 rồi quay lại B2 để giảm T.
"""
import math
import random
from itertools import count
from core.models import Node, child_node, solution

def default_schedule(t):
  return max(0, 10 - 0.1 * t)

def SIMULATED_ANNEALING(problem, schedule=default_schedule):
  current = Node(problem.initial_state)
  for t in count(1):
    # cập nhật T mỗi vòng, kể cả khi vòng trước giữ nguyên thứ tự cây
    T = schedule(t)
    if T <= 0:
      return solution(current)
    actions = problem.actions(current.state)
    if not actions:
      return solution(current)

    # Chọn ngẫu nhiên một cặp cây để đổi chỗ
    neighbor = child_node(problem, current, random.choice(actions))

    # value càng lớn càng tốt nên delta <= 0 là tốt hơn hoặc bằng hiện tại
    delta = problem.value(current.state) - problem.value(neighbor.state)

    if delta <= 0:
      current = neighbor
    else:
      # với cùng mức giảm value, T càng thấp thì ngưỡng chấp nhận càng nhỏ.
      threshold = math.exp(-delta / T)
      if random.random() < threshold:
        current = neighbor

if __name__ == '__main__':
  from core import OrderProblem
  from core.presets import preset_local_search

  farm = preset_local_search()
  problem = OrderProblem(farm, farm.robots[0]['pos'], farm.get_pending_plants())
  states, _, cost = SIMULATED_ANNEALING(problem)
  print(f'Before: {states[0]} | value={problem.value(states[0])}')
  print(f'After: {states[-1]} | value={problem.value(states[-1])} | swaps={cost}')
