"""Core search structures following Russell & Norvig (AIMA)."""


class Node:
  """Search tree node storing state, parent, action, path_cost, and f-value."""

  def __init__(self, state, parent=None, action=None, path_cost=0, f=0):
    self.state = state
    self.parent = parent
    self.action = action
    self.path_cost = path_cost
    self.f = f

  def __eq__(self, other):
    return isinstance(other, Node) and self.state == other.state

  def __lt__(self, other):
    return (self.f, self.path_cost) < (other.f, other.path_cost)


def child_node(problem, node, action):
  """Create a child node by applying `action` to `node`."""
  next_state = problem.result(node.state, action)
  step = problem.step_cost(node.state, action)
  return Node(
      state=next_state,
      parent=node,
      action=action,
      path_cost=node.path_cost + step,
  )


def expand(problem, node):
  """Generate all valid successor nodes from `node`."""
  return [child_node(problem, node, action) for action in problem.actions(node.state)]


def solution(node):
  """Trace back from goal node to root, returning (states, actions, total_cost)."""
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
