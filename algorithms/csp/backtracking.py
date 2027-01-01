"""Backtracking Search (CSP)
=> ở bài toán này ta dùng CSP để xem robot nào cần chăm sóc cây nào chứ chưa cần tìm đường đi

1. ý tưởng: phân công từng cây cho robot
   + thỏa mãn các ràng buộc về nước, phân bón, pin và thời gian
   + nếu gặp ngõ cụt thì quay lại phép gán trước đó và thử robot khác

2. các bước thực hiện:
   B1: khởi tạo assignment rỗng để lưu các cặp cây và robot
   B2: nếu tất cả cây đã được phân công thì trả về assignment
   B3: chọn cây chưa được gán và lần lượt thử từng robot trong domain (tập robot có thể phụ trách cây đó)
   B4: nếu phép gán thỏa mãn các ràng buộc thì gán cây cho robot và đệ quy từ B2
   B5: nếu tìm được lời giải thì trả về kết quả /
       nếu thất bại thì xóa phép gán vừa thử và thử robot tiếp theo
   B6: nếu đã thử hết robot mà vẫn không tìm được lời giải thì trả về None cho lời gọi hiện tại
"""
def BACKTRACKING_SEARCH(csp):
  return BACKTRACK(csp, {})

def BACKTRACK(csp, assignment):
  if len(assignment) == len(csp.variables):
    return assignment

  # gán cây theo thứ tự có sẵn trong csp.variables
  var = csp.variables[len(assignment)]
  for robot in csp.domains[var]:
    if csp.is_consistent(var, robot, assignment):
      assignment[var] = robot
      result = BACKTRACK(csp, assignment)
      if result is not None:
        return result
      # các cây còn lại không phân công được nên thử robot khác cho cây này
      del assignment[var]
  return None

if __name__ == '__main__':
  from core import AssignCSP
  from core.presets import preset_csp

  for overload in (False, True):
    farm = preset_csp(overload)
    csp = AssignCSP(farm.robots, farm.get_pending_plants())
    print(f'Overload={overload} | {BACKTRACKING_SEARCH(csp)}')
