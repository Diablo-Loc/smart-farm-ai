"""Breadth-First Search (BFS) — Nhóm 1: Uninformed Search (AIMA Fig. 3.11).

Dùng chung cho:
- PathProblem: tìm đường robot trên lưới (ít bước nhất).
- BeliefCareProblem: Belief Search mù (Sensorless 64 trạng thái) — state là frozenset,
  nên tuyệt đối không unpack state trong hàm này.
"""
from collections import deque
from core.models import Node, child_node, solution


def BFS(problem):
  node = Node(problem.initial_state)
  explored = {}  # dict giữ thứ tự chèn -> list(explored) là thứ tự loang cho UI
  if problem.is_goal(node.state):
    states, actions, cost = solution(node)
    return states, actions, list(explored), cost

  frontier = deque([node])  # Hàng đợi FIFO
  while frontier:
    node = frontier.popleft()
    explored[node.state] = True
    for action in problem.actions(node.state):
      child = child_node(problem, node, action)
      if child.state not in explored and child not in frontier:
        # Kiểm tra đích ngay khi sinh nút con (early goal test của BFS)
        if problem.is_goal(child.state):
          states, actions, cost = solution(child)
          return states, actions, list(explored), cost
        frontier.append(child)
  return None


if __name__ == '__main__':
  from core import BeliefCareProblem, PathProblem, make_care_beliefs
  from core.presets import preset_complex, preset_pathfinding

  farm = preset_pathfinding()
  prob = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  states, actions, visited, cost = BFS(prob)
  print(f'BFS: {len(actions)} steps | cost={cost} | explored={len(visited)}')

  # Belief Search (BFS) trên tập niềm tin mù 64 trạng thái
  blind_b, _ = make_care_beliefs(*preset_complex().complex_zone)
  b_states, b_actions, b_visited, b_cost = BFS(BeliefCareProblem(blind_b))
  print(f'Belief BFS (Sensorless {len(blind_b)}): {" -> ".join(b_actions)}')
  print(f'  belief sizes: {" -> ".join(str(len(b)) for b in b_states)} | explored={len(b_visited)}')
