"""Nhóm 4 (CSP): AC-3 (Arc Consistency 3) kết hợp Backtracking bám sát mã giả AIMA (Fig. 6.3).

AC-3 lọc nhị phân sơ bộ trên bản sao miền giá trị (không sửa trực tiếp `csp.domains`),
phát hiện sớm trường hợp vô nghiệm (miền rỗng) rồi giao Backtracking hoàn tất phép gán
thỏa đầy đủ ràng buộc tổng tài nguyên (nước, phân bón, thời gian, pin).
"""

from collections import deque


def REVISE(csp, domains, xi, xj):
  """Xóa khỏi domains[xi] mọi robot x không có robot y nào trong domains[xj] tương thích cặp."""
  revised = False
  for x in list(domains[xi]):
    if not any(csp.is_consistent(xi, x, {xj: y}) for y in domains[xj]):
      domains[xi].remove(x)
      revised = True
  return revised


def AC3(csp, domains):
  """Thuật toán AC-3 duyệt hàng đợi cung (xi, xj) cho đến khi mọi cung đều nhất quán."""
  queue = deque((xi, xj) for xi in csp.variables for xj in csp.neighbors[xi])
  while queue:
    xi, xj = queue.popleft()
    if REVISE(csp, domains, xi, xj):
      if len(domains[xi]) == 0:
        return False
      for xk in csp.neighbors[xi]:
        if xk != xj:
          queue.append((xk, xi))
  return True


def BACKTRACK(assignment, csp, domains):
  """Hoàn tất phép gán trên miền đã được AC-3 thu gọn, kiểm tra đủ ràng buộc đa biến."""
  if len(assignment) == len(csp.variables):
    return assignment

  var = next(v for v in csp.variables if v not in assignment)
  for value in domains[var]:
    if csp.is_consistent(var, value, assignment):
      assignment[var] = value
      result = BACKTRACK(assignment, csp, domains)
      if result is not None:
        return result
      del assignment[var]
  return None


def AC3_SEARCH(csp):
  """Chạy AC-3 trên bản sao miền giá trị; nếu không vô nghiệm thì hoàn tất bằng Backtracking."""
  domains = {var: list(vals) for var, vals in csp.domains.items()}
  if not AC3(csp, domains):
    return None
  return BACKTRACK({}, csp, domains)


if __name__ == '__main__':
  from core import AssignCSP
  from core.presets import preset_csp

  for overload in (False, True):
    farm = preset_csp(overload=overload)
    csp = AssignCSP(farm.robots, farm.get_pending_plants())
    print(f'AC-3 (overload={overload}): {AC3_SEARCH(csp)}')
