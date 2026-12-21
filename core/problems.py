"""Mô hình bản đồ trang trại dùng chung (FarmMap) và 6 bài toán chuẩn AIMA cho đề T11."""

from collections import deque
from itertools import product

# 4 hướng di chuyển cố định trên lưới 2D (tên hành động, độ lệch (hàng, cột))
DIRECTIONS = [
    ('Up', (-1, 0)),
    ('Down', (1, 0)),
    ('Left', (0, -1)),
    ('Right', (0, 1)),
]
DELTA = dict(DIRECTIONS)


def manhattan(p1, p2):
  """Khoảng cách Manhattan giữa 2 tọa độ trên lưới 4 hướng."""
  return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


# =====================================================================
# 0. BẢN ĐỒ TRANG TRẠI DÙNG CHUNG (FarmMap)
# Ký hiệu trên lưới 2D:
#   '.' lối đi thường (cost = 1)     | '#' luống rau & ống tưới (cấm đi)
#   '~' đất bùn ẩm (cost = 2)        | 'W' trạm cấp nước
#   'F' kho phân bón                 | 'S' trạm sạc pin / điểm xuất phát
# =====================================================================
class FarmMap:
  def __init__(self, grid, plants, robots, enemy=None, complex_zone=None):
    self.grid = [list(row) for row in grid]
    self.rows = len(self.grid)
    self.cols = len(self.grid[0])
    # Copy dữ liệu cây & robot (copy cả list allowed_crops để không sửa nhầm preset gốc)
    self.plants = [dict(p) for p in plants]
    self.robots = [
        {**r, 'allowed_crops': list(r.get('allowed_crops', []))}
        for r in robots
    ]
    self.enemy = enemy  # Tọa độ (r, c) của tác nhân cản trở (Nhóm 6)
    # Khu vực nhà kính con 2x2 cho Nhóm 5: (vị_trí_robot_0_đến_3, trạng_thái_4_ô_D/C)
    self.complex_zone = complex_zone or (0, ('D', 'D', 'C', 'D'))

  def in_bounds(self, r, c):
    """Kiểm tra tọa độ (r, c) có nằm trong bản đồ không."""
    return 0 <= r < self.rows and 0 <= c < self.cols

  def passable(self, r, c):
    """Ô đi được khi nằm trong bản đồ và không phải luống rau/ống tưới '#'."""
    return self.in_bounds(r, c) and self.grid[r][c] != '#'

  def move_cost(self, r, c):
    """Ô đất bùn '~' tốn chi phí 2, các ô đi được còn lại tốn 1."""
    return 2 if self.grid[r][c] == '~' else 1

  def find_station(self, code):
    """Tìm tọa độ của trạm 'W', 'F' hoặc 'S' trên bản đồ."""
    for r in range(self.rows):
      for c in range(self.cols):
        if self.grid[r][c] == code:
          return (r, c)
    return None

  @staticmethod
  def plant_needs_care(plant):
    """Trả về True nếu cây cần chăm sóc; cây khỏe mạnh (tất cả = 0/False) sẽ tự bỏ qua."""
    return (
        plant.get('water', 0) > 0
        or plant.get('fert', 0) > 0
        or plant.get('has_pest', False)
        or plant.get('need_check', False)
    )

  def get_pending_plants(self):
    """Lọc danh sách các cây đang có yêu cầu chăm sóc từ hệ thống quản lý."""
    return [p for p in self.plants if self.plant_needs_care(p)]

  @staticmethod
  def get_plant_tasks(plant):
    """Liệt kê đúng các thao tác robot cần làm khi ghé thăm cây (dùng cho nhật ký UI)."""
    tasks = []
    if plant.get('has_pest'):
      tasks.append('Treat pest')
    if plant.get('water', 0) > 0:
      tasks.append(f"Water ({plant['water']})")
    if plant.get('fert', 0) > 0:
      tasks.append(f"Fertilize ({plant['fert']})")
    if plant.get('need_check'):
      tasks.append('Check soil moisture')
    tasks.append(f"Log growth ({plant.get('growth_stage', 'Healthy')})")
    return tasks

  def shortest_cost_between(self, start, goal):
    """Tính chi phí đường đi rẻ nhất thực tế giữa 2 ô (né '#' và tính bùn '~'=2)."""
    if start == goal:
      return 0
    dist = {start: 0}
    queue = deque([start])
    while queue:
      r, c = queue.popleft()
      for _, (dr, dc) in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if not self.passable(nr, nc):
          continue
        ncost = dist[(r, c)] + self.move_cost(nr, nc)
        if (nr, nc) not in dist or ncost < dist[(nr, nc)]:
          dist[(nr, nc)] = ncost
          queue.append((nr, nc))
    return dist.get(goal, manhattan(start, goal) * 3)


# =====================================================================
# NHÓM 1 & 2: TÌM ĐƯỜNG ĐI (Uninformed & Informed Search)
# =====================================================================
class PathProblem:
  """Tìm đường từ `start` đến `goal` (ô cây cần chăm hoặc trạm W/F/S)."""

  def __init__(self, farm, start, goal):
    self.farm = farm
    self.initial_state = start  # Tọa độ xuất phát (r, c)
    self.goal = goal            # Tọa độ đích (r, c)

  def is_goal(self, state):
    return state == self.goal

  def actions(self, state):
    # Trả về các hướng đi hợp lệ không đụng biên và không đụng luống '#'
    r, c = state
    return [
        name for name, (dr, dc) in DIRECTIONS if self.farm.passable(r + dr, c + dc)
    ]

  def result(self, state, action):
    r, c = state
    dr, dc = DELTA[action]
    return (r + dr, c + dc)

  def step_cost(self, state, action):
    nr, nc = self.result(state, action)
    return self.farm.move_cost(nr, nc)

  def h(self, state):
    """Heuristic Manhattan: luôn <= chi phí thật (Admissible & Consistent) vì mọi bước >= 1."""
    return manhattan(state, self.goal)


# =====================================================================
# NHÓM 3: TỐI ƯU THỨ TỰ CHĂM CÂY (Local Search: HC, SA, LBS)
# =====================================================================
class OrderProblem:
  """Tối ưu thứ tự ghé thăm các cây cần chăm (trạng thái là tuple mã cây, đổi chỗ 2 cây)."""

  def __init__(self, farm, start, plants, priority_weight=2):
    self.farm = farm
    self.start = start
    self.plant_map = {p['id']: p for p in plants}
    self.initial_state = tuple(p['id'] for p in plants)  # VD: ('C1', 'C2', 'C3', 'C4')
    self.priority_weight = priority_weight

    # Tính sẵn bảng khoảng cách thật giữa vị trí đầu và mọi cặp cây để tra cứu nhanh
    points = [start] + [p['pos'] for p in plants]
    self._dist = {}
    for p1 in points:
      for p2 in points:
        if (p1, p2) not in self._dist:
          self._dist[(p1, p2)] = farm.shortest_cost_between(p1, p2)

  def is_goal(self, state):
    # Bài toán tối ưu hóa không có đích cứng; trả False để LBS/HC chạy đến cực đại
    return False

  def actions(self, state):
    # Hành động lân cận: mọi cặp chỉ số (i, j) để hoán đổi vị trí 2 cây (2-swap)
    n = len(state)
    return [(i, j) for i in range(n) for j in range(i + 1, n)]

  def result(self, state, action):
    i, j = action
    lst = list(state)
    lst[i], lst[j] = lst[j], lst[i]
    return tuple(lst)

  def step_cost(self, state, action):
    return 1

  def route_cost(self, state):
    """Tổng chi phí di chuyển thực tế khi đi lần lượt theo thứ tự trong `state`."""
    curr = self.start
    total = 0
    for pid in state:
      nxt = self.plant_map[pid]['pos']
      total += self._dist[(curr, nxt)]
      curr = nxt
    return total

  def value(self, state):
    """Hàm mục tiêu VALUE(s) (càng lớn càng tốt): vừa rút ngắn đường vừa cứu cây ưu tiên cao sớm."""
    travel = self.route_cost(state)
    priority_penalty = sum(
        idx * self.plant_map[pid].get('priority', 1)
        for idx, pid in enumerate(state)
    )
    return -(travel + self.priority_weight * priority_penalty)


# =====================================================================
# NHÓM 4: PHÂN CÔNG ĐA ROBOT (Constraint Satisfaction Problem — CSP)
# =====================================================================
class AssignCSP:
  """Bài toán CSP <X, D, C>: gán từng cây cần chăm cho 1 robot thỏa mọi ràng buộc."""

  def __init__(self, robots, plants):
    self.plant_map = {p['id']: p for p in plants}
    self.robot_map = {r['id']: r for r in robots}
    self.variables = [p['id'] for p in plants]  # Tập biến X: danh sách mã cây

    # Tập miền giá trị D: chỉ lấy các robot chăm được đúng loại cây (allowed_crops)
    self.domains = {}
    for p in plants:
      crop = p.get('crop_type')
      valid_robots = [
          r['id']
          for r in robots
          if not r.get('allowed_crops') or crop in r['allowed_crops']
      ]
      self.domains[p['id']] = valid_robots

    # Các cây dùng chung định mức tài nguyên của robot nên ràng buộc lẫn nhau
    self.neighbors = {
        v: [u for u in self.variables if u != v] for v in self.variables
    }

  def is_consistent(self, var, robot_id, assignment):
    """Kiểm tra nếu giao cây `var` cho `robot_id` thì có vượt nước, phân, thời gian, pin không."""
    if robot_id not in self.domains[var]:
      return False

    robot = self.robot_map[robot_id]
    # Gom các cây đã giao cho `robot_id` cộng thêm cây `var` đang xét
    assigned = [
        self.plant_map[v]
        for v, rid in assignment.items()
        if rid == robot_id and v != var
    ]
    assigned.append(self.plant_map[var])

    total_water = sum(p.get('water', 0) for p in assigned)
    total_fert = sum(p.get('fert', 0) for p in assigned)
    total_time = sum(p.get('care_time', 1) for p in assigned)
    # Ước lượng cận trên tuyến tính cho pin tiêu thụ (độc lập với thứ tự ghé cây)
    total_bat = sum(
        manhattan(robot['pos'], p['pos']) + 2 for p in assigned
    )

    return (
        total_water <= robot['max_water']
        and total_fert <= robot['max_fert']
        and total_time <= robot.get('max_time', 999)
        and total_bat <= robot['battery']
    )


# =====================================================================
# NHÓM 5: MÔI TRƯỜNG PHỨC TẠP (AND-OR & Belief Search trên khu vực 2x2)
# =====================================================================
class ComplexCareProblem:
  """Khu vực nhà kính con 2x2 (ô 0..3): 'D' = khô/cần chăm, 'C' = đã đủ ẩm."""

  def __init__(self, initial_state):
    self.initial_state = initial_state  # (vị_trí_0..3, ('D', 'D', 'C', 'D'))

  def is_goal(self, state):
    return state[1] == ('C', 'C', 'C', 'C')

  def actions(self, state):
    pos, cells = state
    acts = ['Care'] if cells[pos] == 'D' else []
    r, c = divmod(pos, 2)
    if r > 0:
      acts.append('Up')
    if r < 1:
      acts.append('Down')
    if c > 0:
      acts.append('Left')
    if c < 1:
      acts.append('Right')
    return acts

  def result(self, state, action):
    pos, cells = state
    new_cells = list(cells)
    if action == 'Care':
      new_cells[pos] = 'C'
    elif action == 'Up':
      pos -= 2
    elif action == 'Down':
      pos += 2
    elif action == 'Left':
      pos -= 1
    elif action == 'Right':
      pos += 1
    return (pos, tuple(new_cells))

  def results(self, state, action):
    """Mô phỏng thời tiết bất định cho AND-OR: khi Care có thể gặp mưa làm ẩm thêm 1 ô khô."""
    s1 = self.result(state, action)
    if action != 'Care':
      return [s1]
    pos, cells = s1
    dry = [i for i, val in enumerate(cells) if val == 'D']
    if not dry:
      return [s1]
    c2 = list(cells)
    c2[dry[0]] = 'C'
    return [s1, (pos, tuple(c2))]

  def step_cost(self, state, action):
    return 1


class BeliefCareProblem:
  """Bài toán không gian tập niềm tin (Mù 64 trạng thái & Quan sát 1 phần 8 trạng thái)."""

  def __init__(self, initial_belief):
    self.initial_state = frozenset(initial_belief)
    self._base = ComplexCareProblem((0, ('D', 'D', 'D', 'D')))

  def is_goal(self, belief):
    # Đích khi MỌI trạng thái khả dĩ trong tập niềm tin đều sạch/đủ ẩm
    return all(self._base.is_goal(s) for s in belief)

  def actions(self, belief):
    # Hợp các hành động hợp lệ từ mọi trạng thái trong tập niềm tin
    acts = []
    for s in belief:
      for a in self._base.actions(s):
        if a not in acts:
          acts.append(a)
    return acts

  def result(self, belief, action):
    # Áp dụng `action` lên từng trạng thái; trạng thái nào đụng tường/không hợp lệ thì đứng yên
    return frozenset(
        self._base.result(s, action) if action in self._base.actions(s) else s
        for s in belief
    )

  def step_cost(self, belief, action):
    return 1

  def h(self, belief):
    return max(s[1].count('D') for s in belief)


def make_care_beliefs(pos, cells):
  """Tạo tập niềm tin ban đầu: Mù hoàn toàn (64 trạng thái) và Quan sát 1 phần (8 trạng thái)."""
  all_cells = list(product(('D', 'C'), repeat=4))
  blind_belief = [(p, c) for p in range(4) for c in all_cells]
  partial_belief = [(pos, c) for c in all_cells if c[pos] == cells[pos]]
  return blind_belief, partial_belief


# =====================================================================
# NHÓM 6: TÌM KIẾM ĐỐI KHÁNG (Adversarial Search: Minimax / Alpha-Beta)
# =====================================================================
class AdversarialFarmProblem:
  """MAX = Robot chăm cây cố tới `goal`; MIN = Tác nhân cản trở cố áp sát chặn đường."""

  def __init__(self, farm, robot_start, enemy_start, goal):
    self.farm = farm
    self.initial_state = (robot_start, enemy_start)
    self.goal = goal
    # Tính sẵn bảng khoảng cách bước thật tới đích (né tường '#') để EVAL không chui vào hốc cụt
    self._dist_to_goal = self._bfs_dist_from_goal()

  def _bfs_dist_from_goal(self):
    """BFS ngược 1 lần từ `goal` ra mọi ô đi được trên bản đồ."""
    dist = {self.goal: 0}
    queue = deque([self.goal])
    while queue:
      r, c = queue.popleft()
      for _, (dr, dc) in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if self.farm.passable(nr, nc) and (nr, nc) not in dist:
          dist[(nr, nc)] = dist[(r, c)] + 1
          queue.append((nr, nc))
    return dist

  def is_terminal(self, state):
    """Kết thúc thật (TERMINAL-TEST) khi robot tới đích (thắng) hoặc đụng tác nhân cản (thua)."""
    robot, enemy = state
    return robot == self.goal or robot == enemy

  def utility(self, state):
    """Điểm UTILITY tại trạng thái kết thúc: +100 thắng, -100 thua."""
    robot, enemy = state
    if robot == self.goal:
      return 100
    if robot == enemy:
      return -100
    return 0

  def actions(self, state, is_max):
    # Trả về các hướng đi hợp lệ của robot (is_max=True) hoặc tác nhân cản (is_max=False)
    r, c = state[0] if is_max else state[1]
    return [
        name for name, (dr, dc) in DIRECTIONS if self.farm.passable(r + dr, c + dc)
    ]

  def result(self, state, action, is_max):
    robot, enemy = state
    dr, dc = DELTA[action]
    if is_max:
      return ((robot[0] + dr, robot[1] + dc), enemy)
    return (robot, (enemy[0] + dr, enemy[1] + dc))

  def evaluate(self, state):
    """Hàm đánh giá EVAL(s) khi chạm ngưỡng cắt độ sâu: ưu tiên gần đích và giữ khoảng cách với MIN."""
    if self.is_terminal(state):
      return self.utility(state)
    robot, enemy = state
    d_goal = self._dist_to_goal.get(robot, manhattan(robot, self.goal) * 3)
    d_enemy = manhattan(robot, enemy)
    return -3 * d_goal + d_enemy
