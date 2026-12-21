# Team Contribution & Coding Guide (`CONTRIBUTING.md`)

Follow this guide so all 3 team members can implement algorithms in parallel with **zero merge conflicts** and seamless UI integration.

## 1. Coding Standards & Rules
- **Textbook AIMA style:** Follow the pseudocode from *Russell & Norvig (AIMA)* closely. Keep functions short, clear, and easy to explain during Q&A.
- **Standard library only:** Use only Python built-ins (`collections`, `itertools`, `math`, `random`) and `core.models` (`Node`, `child_node`, `expand`, `solution`). Do **not** add external libraries, unnecessary classes, or complex optimizations (e.g. keep plain `list`/`deque` instead of `heapq`).
- **One file per algorithm:** Place each algorithm in its own file under its group folder (e.g. `algorithms/uninformed/bfs.py` defining `def BFS(problem):`).
- **Do not touch shared files:** On algorithm branches, **do not edit** `core/`, `ui/`, or `algorithms/__init__.py`. The team lead registers merged functions in `algorithms/__init__.py` when merging each Pull Request.
- **Keep states opaque & problem objects read-only:**
  - Never unpack `r, c = node.state` inside an algorithm — Group 1 algorithms (`BFS`, `DFS`, `UCS`, `DLS`, `IDS`) are reused directly on `BeliefCareProblem` (where `state` is a `frozenset`).
  - Never mutate `csp.domains` in-place; copy domains locally if implementing Forward Checking or AC-3.
- **Always provide default parameter values:** Optional parameters must have defaults (`limit=12`, `schedule=default_schedule`, `k=3`, `max_depth=4`, `is_max=True`) so UI and contract tests can call every function cleanly.

## 2. Input / Output Contract by Group

| Group | Input Signature | Required Return Value |
| :--- | :--- | :--- |
| **1. Uninformed** | `ALGO(problem)` *(DLS: `DLS(problem, limit=12)`)* | `(states, actions, explored, cost)` where `explored` is an ordered `list` of visited states (use `explored = {}` then `list(explored)`; recursive DLS/IDS pass `explored = []` and avoid cycles on current path). Return `None` on failure (`'cutoff'` for DLS). |
| **2. Informed** | `ALGO(problem)` | Same 4-tuple `(states, actions, explored, cost)` or `None`. |
| **3. Local Search** | `ALGO(problem)` *(SA: `schedule=default_schedule`, LBS: `k=3`)* | `(states, actions, cost)` from `solution(node)`. `states[-1]` is the final optimized plant order. |
| **4. CSP** | `ALGO(csp)` | `dict` `{plant_id: robot_id}` or `None` if unsolvable. |
| **5. Complex Env** | `AND_OR_SEARCH(problem)` *(Belief reuses Group 1)* | `[action, {state: subplan}]` or `'failure'`. |
| **6. Adversarial** | `ALGO(problem, state, max_depth=4, is_max=True)` | `(best_action, best_value, nodes_visited)` |

## 3. Git Workflow (4 Steps)

```bash
# 1. Sync with the latest main branch
git checkout main
git pull origin main

# 2. Create a feature branch for your group
git checkout -b feat/<your-name>-<group>
# Example: git checkout -b feat/an-uninformed

# 3. Implement your file and run tests from the repo root (no PySide6 needed)
python -m algorithms.<group>.<module_name>
python tests/test_contract.py

# 4. Commit, push, and open a Pull Request into `main` on GitHub
git add algorithms/<group>/<module_name>.py
git commit -m "feat(<group>): add <algorithm_name>"
git push -u origin feat/<your-name>-<group>
```

## 4. Starter Templates (Copy-Paste Ready)

### Groups 1 & 2 — Example (`algorithms/uninformed/bfs.py`)
```python
from collections import deque
from core.models import Node, child_node, solution


def BFS(problem):
  node = Node(problem.initial_state)
  explored = {}
  if problem.is_goal(node.state):
    states, actions, cost = solution(node)
    return states, actions, list(explored), cost

  frontier = deque([node])
  while frontier:
    node = frontier.popleft()
    explored[node.state] = True
    for action in problem.actions(node.state):
      child = child_node(problem, node, action)
      if child.state not in explored and child not in frontier:
        if problem.is_goal(child.state):
          states, actions, cost = solution(child)
          return states, actions, list(explored), cost
        frontier.append(child)
  return None


if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  prob = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  states, actions, visited, cost = BFS(prob)
  print(f'BFS: {len(actions)} steps | cost={cost} | explored={len(visited)}')
```

### Group 3 — Signature (`algorithms/local/<algo>.py`)
```python
from core.models import Node, expand, solution


def HILL_CLIMBING(problem):
  # Use problem.initial_state, expand(problem, current), problem.value(state)
  # Return solution(current) -> (states, actions, cost)
  ...
```

### Group 4 — Signature (`algorithms/csp/<algo>.py`)
```python
def BACKTRACKING_SEARCH(csp):
  # Use csp.variables, csp.domains (do NOT mutate in-place), csp.neighbors,
  #     csp.is_consistent(var, val, assignment)
  # Note: is_consistent checks full n-ary resource limits (fits Backtracking,
  #       MRV, LCV, Forward Checking). For AC-3, use csp.is_consistent(xi, x, {xj: y})
  #       as pairwise pre-filtering before full Backtracking checks.
  # Return {plant_id: robot_id} or None
  ...
```

### Group 5 — Signature (`algorithms/complex_env/<algo>.py`)
```python
def AND_OR_SEARCH(problem):
  # Use problem.initial_state, problem.is_goal(s), problem.actions(s), problem.results(s, a)
  # Return [action, {state: subplan}] or 'failure'
  ...
```

### Group 6 — Signature (`algorithms/adversarial/<algo>.py`)
```python
def ALPHA_BETA_SEARCH(problem, state, max_depth=4, is_max=True):
  # Use problem.is_terminal(s), problem.utility(s), problem.evaluate(s),
  #     problem.actions(s, is_max), problem.result(s, a, is_max)
  # Return (best_action, best_value, nodes_visited)
  ...
```
