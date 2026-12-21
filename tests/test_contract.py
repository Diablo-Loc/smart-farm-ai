"""Contract tests for core/ and all registered algorithms in REGISTRY.

Run from the repository root (no PySide6 required):
    python tests/test_contract.py
"""

import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
  sys.path.insert(0, ROOT_DIR)

from algorithms import REGISTRY
from core import (
    AdversarialFarmProblem,
    AssignCSP,
    BeliefCareProblem,
    ComplexCareProblem,
    Node,
    OrderProblem,
    PathProblem,
    expand,
    make_care_beliefs,
    solution,
)
from core.presets import (
    preset_adversarial,
    preset_complex,
    preset_csp,
    preset_local_search,
    preset_pathfinding,
)


def test_core_base():
  """Verify core models, all 6 problem classes, and all 5 presets."""
  # 1. FarmMap & PathProblem
  farm = preset_pathfinding()
  assert farm.rows == 8 and farm.cols == 8
  assert farm.find_station('W') == (0, 6)
  assert farm.find_station('F') == (4, 6)
  assert farm.find_station('S') == (6, 1)
  pending = farm.get_pending_plants()
  assert [p['id'] for p in pending] == ['C1', 'C2', 'C3', 'C4'], 'Healthy C5 must be skipped'

  prob_path = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  root = Node(prob_path.initial_state)
  children = expand(prob_path, root)
  assert len(children) >= 1
  states, acts, cost = solution(children[0])
  assert len(states) == 2 and len(acts) == 1 and cost >= 1
  assert farm.shortest_cost_between((6, 0), (2, 4)) == 10

  # 2. OrderProblem (Local Search)
  farm_local = preset_local_search()
  prob_order = OrderProblem(farm_local, farm_local.robots[0]['pos'], farm_local.get_pending_plants())
  assert len(prob_order.initial_state) == 5
  assert prob_order.value(prob_order.initial_state) < 0

  # 3. AssignCSP (Normal & Overload)
  farm_csp = preset_csp(overload=False)
  csp = AssignCSP(farm_csp.robots, farm_csp.get_pending_plants())
  assert set(csp.variables) == {'C1', 'C2', 'C3', 'C4'}
  assert 'R2' not in csp.domains['C2'], 'R2 does not handle Tomato'
  assert csp.is_consistent('C2', 'R1', {})

  # 4. ComplexCareProblem & BeliefCareProblem
  farm_cx = preset_complex()
  pos, cells = farm_cx.complex_zone
  cx_prob = ComplexCareProblem((pos, cells))
  assert len(cx_prob.results((pos, cells), 'Care')) == 2
  blind_b, partial_b = make_care_beliefs(pos, cells)
  assert len(blind_b) == 64 and len(partial_b) == 8
  b_prob = BeliefCareProblem(partial_b)
  assert not b_prob.is_goal(b_prob.initial_state)

  # 5. AdversarialFarmProblem & safety guards
  farm_adv = preset_adversarial()
  assert all(p['pos'] != farm_adv.enemy for p in farm_adv.plants), 'enemy overlaps a plant'
  adv_prob = AdversarialFarmProblem(farm_adv, farm_adv.robots[0]['pos'], farm_adv.enemy, (2, 4))
  assert not adv_prob.is_terminal(adv_prob.initial_state)
  assert adv_prob.utility(((2, 4), (7, 7))) == 100
  assert adv_prob.utility(((7, 7), (7, 7))) == -100
  # Pocket (4,4) is blocked from (2,4) by '#' walls -> real distance > Manhattan (2)
  assert adv_prob._dist_to_goal[(4, 4)] > 2

  # Node comparison & deep-copy safety
  assert Node((0, 0), path_cost=1, f=2) < Node((0, 1), path_cost=1, f=3)
  farm_adv.robots[0]['allowed_crops'].append('TestCrop')
  assert 'TestCrop' not in preset_adversarial().robots[0]['allowed_crops']

  print('[OK] Core base and all 5 presets passed.')


def verify_path_result(prob, res, name):
  assert isinstance(res, tuple) and len(res) == 4, (
      f'{name} must return a 4-tuple (states, actions, explored, cost)'
  )
  states, actions, explored, cost = res
  assert isinstance(states, list) and isinstance(actions, list)
  assert isinstance(explored, list), f'{name}: explored must be an ordered list'
  assert states[0] == prob.initial_state and prob.is_goal(states[-1])
  assert len(states) == len(actions) + 1
  calc_cost = 0
  for i, act in enumerate(actions):
    assert act in prob.actions(states[i]), f'{name}: invalid action {act}'
    assert prob.result(states[i], act) == states[i + 1]
    calc_cost += prob.step_cost(states[i], act)
  assert calc_cost == cost, f'{name}: cost mismatch ({cost} != {calc_cost})'


def test_registered_algorithms():
  """Validate every algorithm registered in algorithms/__init__.py."""
  total_tested = 0

  # Groups 1 & 2 (plus verify Group 1 works opaquely on BeliefCareProblem!)
  farm = preset_pathfinding()
  prob_path = PathProblem(farm, farm.robots[0]['pos'], (2, 4))
  _, partial_b = make_care_beliefs(*preset_complex().complex_zone)
  prob_belief = BeliefCareProblem(partial_b)
  for group in ('uninformed', 'informed'):
    for name, fn in REGISTRY[group].items():
      res = fn(prob_path, 12) if name.upper() == 'DLS' else fn(prob_path)
      assert res is not None and res != 'cutoff', f'{name} failed to find a path on Preset 1'
      verify_path_result(prob_path, res, name)
      print(f'  [PASS] {group}/{name}: {len(res[1])} steps | cost={res[3]} | explored={len(res[2])}')
      if group == 'uninformed':
        res_b = fn(prob_belief, 10) if name.upper() == 'DLS' else fn(prob_belief)
        assert res_b is not None and res_b != 'cutoff', f'{name} failed on BeliefCareProblem'
        verify_path_result(prob_belief, res_b, f'{name}[Belief]')
      total_tested += 1

  # Group 3
  farm_local = preset_local_search()
  prob_order = OrderProblem(farm_local, farm_local.robots[0]['pos'], farm_local.get_pending_plants())
  for name, fn in REGISTRY['local'].items():
    res = fn(prob_order)
    assert isinstance(res, tuple) and len(res) == 3, f'{name} must return (states, actions, cost)'
    final_order = res[0][-1]
    assert set(final_order) == set(prob_order.initial_state)
    print(f'  [PASS] local/{name}: order={final_order} | value={prob_order.value(final_order)}')
    total_tested += 1

  # Group 4
  farm_csp = preset_csp(overload=False)
  farm_over = preset_csp(overload=True)
  for name, fn in REGISTRY['csp'].items():
    csp = AssignCSP(farm_csp.robots, farm_csp.get_pending_plants())
    domains_before = {k: list(v) for k, v in csp.domains.items()}
    assign = fn(csp)
    assert csp.domains == domains_before, f'{name} must not mutate csp.domains in-place'
    assert isinstance(assign, dict) and set(assign.keys()) == set(csp.variables)
    for var, rid in assign.items():
      assert csp.is_consistent(var, rid, assign), f'{name} violated constraints at {var}={rid}'
    csp_over = AssignCSP(farm_over.robots, farm_over.get_pending_plants())
    assert fn(csp_over) is None, f'{name} must return None on overload preset'
    print(f'  [PASS] csp/{name}: {assign}')
    total_tested += 1

  # Group 5 (AND-OR)
  farm_cx = preset_complex()
  cx_prob = ComplexCareProblem(farm_cx.complex_zone)
  for name, fn in REGISTRY['complex_env'].items():
    plan = fn(cx_prob)
    assert plan != 'failure' and isinstance(plan, list), f'{name} must return a conditional plan'
    print(f'  [PASS] complex_env/{name}: valid conditional plan')
    total_tested += 1

  # Group 6
  farm_adv = preset_adversarial()
  adv_prob = AdversarialFarmProblem(farm_adv, farm_adv.robots[0]['pos'], farm_adv.enemy, (2, 4))
  for name, fn in REGISTRY['adversarial'].items():
    res = fn(adv_prob, adv_prob.initial_state, 4, True)
    assert isinstance(res, tuple) and len(res) == 3, f'{name} must return (best_action, best_val, nodes)'
    act, val, nodes = res
    assert act in adv_prob.actions(adv_prob.initial_state, True)
    print(f'  [PASS] adversarial/{name}: action={act} | val={val} | nodes={nodes}')
    total_tested += 1

  if total_tested == 0:
    print('[INFO] No algorithms registered yet — core contract ready for team implementation.')
  else:
    print(f'[OK] Verified {total_tested} registered algorithms.')


if __name__ == '__main__':
  test_core_base()
  test_registered_algorithms()
