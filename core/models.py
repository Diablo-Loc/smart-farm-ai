"""Cấu trúc lõi cho cây tìm kiếm chuẩn giáo trình Russell & Norvig (AIMA)."""


class Node:
  """Một nút trên cây tìm kiếm: lưu trạng thái, nút cha, hành động, chi phí g và f."""

  def __init__(self, state, parent=None, action=None, path_cost=0, f=0):
    self.state = state          # Trạng thái hiện tại (vd: tọa độ (r, c) hoặc frozenset)
    self.parent = parent        # Nút cha (dùng truy ngược đường đi)
    self.action = action        # Hành động đi từ nút cha tới nút này
    self.path_cost = path_cost  # Tổng chi phí g(n) từ trạng thái đầu
    self.f = f                  # Giá trị đánh giá f(n) dùng cho GBFS, A*, RBFS

  def __eq__(self, other):
    # Hai nút bằng nhau khi có cùng trạng thái (phục vụ kiểm tra `child not in frontier`)
    return isinstance(other, Node) and self.state == other.state

  def __lt__(self, other):
    # So sánh khi dùng heapq hoặc min(frontier) nếu hai nút cần xếp thứ tự
    return (self.f, self.path_cost) < (other.f, other.path_cost)


def child_node(problem, node, action):
  """Sinh nút con khi thực hiện `action` từ `node`."""
  next_state = problem.result(node.state, action)
  step = problem.step_cost(node.state, action)
  return Node(
      state=next_state,
      parent=node,
      action=action,
      path_cost=node.path_cost + step,
  )


def expand(problem, node):
  """Mở rộng toàn bộ nút con hợp lệ của `node`."""
  return [child_node(problem, node, action) for action in problem.actions(node.state)]


def solution(node):
  """Truy ngược từ nút đích về gốc, trả về (danh_sach_trang_thai, danh_sach_hanh_dong, tong_chi_phi)."""
  states, actions = [], []
  total_cost = node.path_cost
  while node is not None:
    states.append(node.state)
    if node.action is not None:
      actions.append(node.action)
    node = node.parent
  states.reverse()
  actions.reverse()
  return states, actions, total_cost
