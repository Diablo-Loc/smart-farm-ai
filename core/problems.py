"""Shared farm environment (FarmMap) and AIMA problem classes for Topic T11."""

from collections import deque
from itertools import product

DIRECTIONS = [
    ('Up', (-1, 0)),
    ('Down', (1, 0)),
    ('Left', (0, -1)),
    ('Right', (0, 1)),
]
DELTA = dict(DIRECTIONS)


def manhattan(p1, p2):
  return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


# Shared 2D grid map of the smart farm / greenhouse.
# Cell symbols:
#   '.' walkway (cost=1) | '#' crop bed & irrigation pipes (impassable)
#   '~' muddy soil (cost=2) | 'W' water station | 'F' fertilizer shed | 'S' charging station
class FarmMap:
  def __init__(self, grid, plants, robots, enemy=None, complex_zone=None):
    self.grid = [list(row) for row in grid]
    self.rows = len(self.grid)
    self.cols = len(self.grid[0])
    self.plants = [dict(p) for p in plants]
    self.robots = [
        {**r, 'allowed_crops': list(r.get('allowed_crops', []))}
        for r in robots
    ]
    self.enemy = enemy  # Moving obstacle position (r, c) for Group 6
    # 2x2 sub-zone for Group 5: (robot_cell_idx, ('D', 'D', 'C', 'D'))
    self.complex_zone = complex_zone or (0, ('D', 'D', 'C', 'D'))

  def in_bounds(self, r, c):
    return 0 <= r < self.rows and 0 <= c < self.cols

  def passable(self, r, c):
    return self.in_bounds(r, c) and self.grid[r][c] != '#'

  def move_cost(self, r, c):
    return 2 if self.grid[r][c] == '~' else 1

  def find_station(self, code):
    """Find coordinates of station 'W', 'F', or 'S' on the map."""
    for r in range(self.rows):
      for c in range(self.cols):
        if self.grid[r][c] == code:
          return (r, c)
    return None

  @staticmethod
  def plant_needs_care(plant):
    """Return True if the plant requires any care task; healthy plants are skipped."""
    return (
        plant.get('water', 0) > 0
        or plant.get('fert', 0) > 0
        or plant.get('has_pest', False)
        or plant.get('need_check', False)
    )

  def get_pending_plants(self):
    """Return all plants currently requesting care from the farm management system."""
    return [p for p in self.plants if self.plant_needs_care(p)]

  @staticmethod
  def get_plant_tasks(plant):
    """List exact care actions performed when a robot visits the plant."""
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
    """Compute shortest weighted path cost between two cells (used by OrderProblem)."""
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


# Group 1 & 2: Pathfinding (Uninformed & Informed Search)
class PathProblem:
  """Find a path from `start` to `goal` (target crop or resource station W/F/S)."""

  def __init__(self, farm, start, goal):
    self.farm = farm
    self.initial_state = start  # (r, c)
    self.goal = goal            # (r, c)

  def is_goal(self, state):
    return state == self.goal

  def actions(self, state):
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
    """Manhattan heuristic — admissible and consistent on a 4-neighbor grid (cost >= 1)."""
    return manhattan(state, self.goal)


# Group 3: Task Ordering Optimization (Local Search: HC, SA, LBS)
class OrderProblem:
  """Optimize the visiting order of pending plants (complete-state, 2-swap neighborhood)."""

  def __init__(self, farm, start, plants, priority_weight=2):
    self.farm = farm
    self.start = start
    self.plant_map = {p['id']: p for p in plants}
    self.initial_state = tuple(p['id'] for p in plants)
    self.priority_weight = priority_weight

    # Precompute real shortest path costs between start and all plant pairs
    points = [start] + [p['pos'] for p in plants]
    self._dist = {}
    for p1 in points:
      for p2 in points:
        if (p1, p2) not in self._dist:
          self._dist[(p1, p2)] = farm.shortest_cost_between(p1, p2)

  def is_goal(self, state):
    return False

  def actions(self, state):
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
    """Total travel cost following the plant visiting order in `state`."""
    curr = self.start
    total = 0
    for pid in state:
      nxt = self.plant_map[pid]['pos']
      total += self._dist[(curr, nxt)]
      curr = nxt
    return total

  def value(self, state):
    """Objective VALUE(s) to maximize: shorter route + handle high-priority crops earlier."""
    travel = self.route_cost(state)
    priority_penalty = sum(
        idx * self.plant_map[pid].get('priority', 1)
        for idx, pid in enumerate(state)
    )
    return -(travel + self.priority_weight * priority_penalty)


# Group 4: Multi-Robot Task Allocation (Constraint Satisfaction Problem)
class AssignCSP:
  """CSP <X, D, C> assigning pending plants to multiple robots under resource constraints."""

  def __init__(self, robots, plants):
    self.plant_map = {p['id']: p for p in plants}
    self.robot_map = {r['id']: r for r in robots}
    self.variables = [p['id'] for p in plants]

    # Domain D: robots allowed to service each plant's crop_type
    self.domains = {}
    for p in plants:
      crop = p.get('crop_type')
      valid_robots = [
          r['id']
          for r in robots
          if not r.get('allowed_crops') or crop in r['allowed_crops']
      ]
      self.domains[p['id']] = valid_robots

    # Variables share robot resource capacities, so all variables constrain each other
    self.neighbors = {
        v: [u for u in self.variables if u != v] for v in self.variables
    }

  def is_consistent(self, var, robot_id, assignment):
    """Check crop compatibility, water, fertilizer, care time, and battery constraints."""
    if robot_id not in self.domains[var]:
      return False

    robot = self.robot_map[robot_id]
    assigned = [
        self.plant_map[v]
        for v, rid in assignment.items()
        if rid == robot_id and v != var
    ]
    assigned.append(self.plant_map[var])

    total_water = sum(p.get('water', 0) for p in assigned)
    total_fert = sum(p.get('fert', 0) for p in assigned)
    total_time = sum(p.get('care_time', 1) for p in assigned)
    # Linear upper-bound battery estimate (independent of visiting order)
    total_bat = sum(
        manhattan(robot['pos'], p['pos']) + 2 for p in assigned
    )

    return (
        total_water <= robot['max_water']
        and total_fert <= robot['max_fert']
        and total_time <= robot.get('max_time', 999)
        and total_bat <= robot['battery']
    )


# Group 5: Complex Environment Search (AND-OR & Belief Search on a 2x2 sub-zone)
class ComplexCareProblem:
  """2x2 greenhouse sub-zone (indices 0..3): 'D' = dry/needs care, 'C' = hydrated/cared."""

  def __init__(self, initial_state):
    self.initial_state = initial_state  # (pos_idx, ('D', 'D', 'C', 'D'))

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
    """Nondeterministic weather: 'Care' may also hydrate one additional dry cell via rain."""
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
  """Belief-state search problem (Sensorless: 64 states; Partially Observable: 8 states)."""

  def __init__(self, initial_belief):
    self.initial_state = frozenset(initial_belief)
    self._base = ComplexCareProblem((0, ('D', 'D', 'D', 'D')))

  def is_goal(self, belief):
    return all(self._base.is_goal(s) for s in belief)

  def actions(self, belief):
    acts = []
    for s in belief:
      for a in self._base.actions(s):
        if a not in acts:
          acts.append(a)
    return acts

  def result(self, belief, action):
    return frozenset(
        self._base.result(s, action) if action in self._base.actions(s) else s
        for s in belief
    )

  def step_cost(self, belief, action):
    return 1

  def h(self, belief):
    return max(s[1].count('D') for s in belief)


def make_care_beliefs(pos, cells):
  """Generate initial belief sets for Sensorless (64 states) and Partially Observable (8 states)."""
  all_cells = list(product(('D', 'C'), repeat=4))
  blind_belief = [(p, c) for p in range(4) for c in all_cells]
  partial_belief = [(pos, c) for c in all_cells if c[pos] == cells[pos]]
  return blind_belief, partial_belief


# Group 6: Adversarial Search (Minimax / Alpha-Beta Pruning)
class AdversarialFarmProblem:
  """MAX = Agricultural robot heading to `goal`; MIN = Moving obstacle trying to intercept."""

  def __init__(self, farm, robot_start, enemy_start, goal):
    self.farm = farm
    self.initial_state = (robot_start, enemy_start)
    self.goal = goal
    self._dist_to_goal = self._bfs_dist_from_goal()

  def _bfs_dist_from_goal(self):
    """Precompute exact shortest step distances from `goal` around '#' obstacles."""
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
    robot, enemy = state
    return robot == self.goal or robot == enemy

  def utility(self, state):
    robot, enemy = state
    if robot == self.goal:
      return 100
    if robot == enemy:
      return -100
    return 0

  def actions(self, state, is_max):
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
    """Heuristic evaluation at CUTOFF-TEST depth (prioritizes progressing toward goal)."""
    if self.is_terminal(state):
      return self.utility(state)
    robot, enemy = state
    d_goal = self._dist_to_goal.get(robot, manhattan(robot, self.goal) * 3)
    d_enemy = manhattan(robot, enemy)
    return -3 * d_goal + d_enemy
