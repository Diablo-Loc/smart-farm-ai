"""Nhóm 1 (Uninformed Search): Iterative Deepening Search (IDS) bám sát mã giả AIMA."""
from itertools import count
from core.models import Node, child_node, solution

def Recursive_DLS(node, problem, limit, path, explored):
  """Tìm kiếm theo chiều sâu có giới hạn (DLS đệ quy), kiểm tra vòng lặp trên nhánh hiện tại."""
  explored[node.state] = True

  if problem.is_goal(node.state):
    states, actions, cost = solution(node)
    return states, actions, list(explored), cost
  elif limit == 0:
    return 'cutoff'
  else:
    cutoff_occurred = False
    for action in problem.actions(node.state):
      child = child_node(problem, node, action)
      # Tránh đi lặp lại trạng thái đang nằm trên cùng nhánh đệ quy (IS-CYCLE)
      if child.state in path:
        continue
      result = Recursive_DLS(child, problem, limit - 1, path | {child.state}, explored)
      if result == 'cutoff':
        cutoff_occurred = True
      elif result != 'failure':
        return result
    if cutoff_occurred:
      return 'cutoff'
    else:
      return 'failure'

def DLS(problem, limit=12):
  """Depth-Limited Search với giới hạn độ sâu `limit`."""
  root = Node(problem.initial_state)
  return Recursive_DLS(root, problem, limit, {root.state}, {})

def IDS(problem):
  """Iterative Deepening Search: tăng dần độ sâu 0, 1, 2, ... cho đến khi gặp đích."""
  for depth in count(0):
    result = DLS(problem, depth)
    if result != 'cutoff':
      return None if result == 'failure' else result

if __name__ == '__main__':
  from core import PathProblem
  from core.presets import preset_pathfinding

  farm = preset_pathfinding()
  prob = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  res = IDS(prob)
  if res:
    states, actions, visited, cost = res
    print(f'IDS -> C2: {len(actions)} steps | cost={cost} | explored={len(visited)}')
    print('Actions:', ' -> '.join(actions))
  else:
    print('IDS: No path found.')