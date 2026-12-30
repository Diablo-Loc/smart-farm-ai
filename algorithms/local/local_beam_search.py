"""Local Beam Search (LBS) — Nhóm 3: Local Search (AIMA 4.1.3).

Giữ k trạng thái tốt nhất (chùm tia) thay vì 1 như Hill Climbing:
mỗi vòng sinh TẤT CẢ hàng xóm của cả k trạng thái, rồi chọn ra k hàng xóm
có VALUE cao nhất làm chùm mới. Dừng khi gặp đích hoặc chùm không còn cải thiện.

Trên OrderProblem: state = thứ tự thăm cây, hàng xóm = đổi chỗ 2 cây (2-swap),
VALUE = -(quãng đường + phạt ưu tiên) -> càng lớn càng tốt.
"""
from core.models import Node, expand, solution


def LOCAL_BEAM_SEARCH(problem, k=3):
  # Khởi tạo chùm từ trạng thái ban đầu (giữ đường đi solution() bắt đầu đúng initial_state)
  beam = [Node(problem.initial_state)]
  best = beam[0]

  while True:
    # Gộp hàng xóm của cả k trạng thái vào 1 tập chung (bỏ trùng theo state)
    successors = {}
    for node in beam:
      for child in expand(problem, node):
        if problem.is_goal(child.state):
          return solution(child)
        if child.state not in successors:
          successors[child.state] = child
    if not successors:
      break

    # Chọn k hàng xóm tốt nhất trong toàn bộ tập (không phải k nhánh độc lập)
    beam = sorted(successors.values(), key=lambda n: problem.value(n.state), reverse=True)[:k]

    # Dừng khi hàng xóm tốt nhất không hơn trạng thái tốt nhất đã có (đạt cực đại)
    if problem.value(beam[0].state) <= problem.value(best.state):
      break
    best = beam[0]

  return solution(best)


if __name__ == '__main__':
  from core import OrderProblem
  from core.presets import preset_local_search

  farm = preset_local_search()
  prob = OrderProblem(farm, farm.robots[0]['pos'], farm.get_pending_plants())
  states, actions, cost = LOCAL_BEAM_SEARCH(prob, k=3)
  print(f'Before: {prob.initial_state} | value={prob.value(prob.initial_state)}')
  print(f'LBS   : {states[-1]} | value={prob.value(states[-1])} | swaps={len(actions)}')
