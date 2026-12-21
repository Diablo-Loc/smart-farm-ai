"""Bộ điều phối chạy 6 nhóm thuật toán từ REGISTRY và đóng gói thành danh sách frame animation.
"""
import math
import random
import time
from collections import deque

from algorithms import REGISTRY
from core import (
    AdversarialFarmProblem,
    AssignCSP,
    BeliefCareProblem,
    ComplexCareProblem,
    OrderProblem,
    PathProblem,
    make_care_beliefs,
)
from ui.farm_view import ROBOT_COLORS

def shortest_path(farm, start, goal):
  """Tìm đường nối ngắn nhất trên FarmMap (dùng nối chặng vẽ animation cho Local/CSP)."""
  if start == goal:
    return [start], 0
  dist, parent = {start: 0}, {start: None}
  q = deque([start])
  while q:
    r, c = q.popleft()
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
      nr, nc = r + dr, c + dc
      if not farm.passable(nr, nc):
        continue
      ncost = dist[(r, c)] + farm.move_cost(nr, nc)
      if (nr, nc) not in dist or ncost < dist[(nr, nc)]:
        dist[(nr, nc)], parent[(nr, nc)] = ncost, (r, c)
        q.append((nr, nc))
  if goal not in parent:
    return None, 0
  pts, cur = [], goal
  while cur is not None:
    pts.append(cur)
    cur = parent[cur]
  pts.reverse()
  return pts, dist[goal]

def call_path_algo(gkey, algo, prob, limit=12):
  """Gọi 1 thuật toán tìm đường trong REGISTRY và đo thời gian chạy (ms) ở bên ngoài."""
  fn = REGISTRY[gkey][algo]
  t0 = time.perf_counter()
  res = fn(prob, limit) if 'DLS' in algo.upper() else fn(prob)
  return res, (time.perf_counter() - t0) * 1000.0

def run_single_path(farm, gkey, algo, start, target_key, res_tuple, show_explored=True, limit=12):
  """Chạy Nhóm 1 & 2 tới 1 mục tiêu (cây hoặc trạm W/F/S), trả về dict kết quả + frames."""
  kind, val = target_key.split(':', 1)
  r1 = farm.robots[0]
  plant = next((p for p in farm.plants if p['id'] == val), None) if kind == 'plant' else None
  goal = farm.find_station(val) if kind == 'station' else (plant['pos'] if plant else None)
  if not goal:
    return {'error': 'Target not found on map.', 'metrics': (0, 0, '-', 0.0, 'Error')}

  res, ms = call_path_algo(gkey, algo, PathProblem(farm, start, goal), limit)
  if res == 'cutoff' or not res:
    msg = f'DLS cutoff reached at limit = {limit}.' if res == 'cutoff' else 'No valid path found (blocked).'
    return {'error': msg, 'metrics': (0, 0, '-', ms, 'Cutoff' if res == 'cutoff' else 'No path')}

  states, actions, explored, cost = res
  note = f'Refill({val})' if kind == 'station' else f"{plant['id']}: {', '.join(farm.get_plant_tasks(plant))}"
  log = f"{algo}: {' -> '.join(actions) or 'Already at goal'}\nAction: {note}"

  frames = []
  # Pha 1: loang từng ô Explored
  if show_explored and explored:
    for i in range(len(explored)):
      frames.append({'phase': 'search', 'explored': explored[: i + 1], 'total': len(explored)})

  # Pha 2: vẽ đường chuẩn & di chuyển robot
  w, f, b = res_tuple
  for i, pos in enumerate(states):
    last = i == len(states) - 1
    cw, cf, cb = w, f, max(0, b - i)
    if last and plant:
      cw, cf = max(0, cw - plant['water']), max(0, cf - plant['fert'])
    elif last and kind == 'station':
      cw = r1['max_water'] if val == 'W' else cw
      cf = r1['max_fert'] if val == 'F' else cf
      cb = r1['battery'] if val == 'S' else cb
    frames.append({
        'phase': 'exec', 'pos': pos, 'paths': [(states, '#10b981')],
        'explored': explored if show_explored else [],
        'w': cw, 'f': cf, 'b': cb, 'cared': plant['id'] if (last and plant) else None,
        'step': i, 'total': max(1, len(states) - 1), 'done': last,
    })
  return {'frames': frames, 'metrics': (len(actions), cost, len(explored), ms, 'Running'), 'log': log}

def run_multi_tour(farm, gkey, algo, start, res_tuple, order=None, header='', limit=12):
  """Chạy chăm nhiều cây liên tiếp, tự ghé trạm W/F/S nạp khi thiếu (có chốt chặn an toàn)."""
  pending = order or sorted(farm.get_pending_plants(), key=lambda p: -p.get('priority', 1))
  if not pending:
    return {'error': 'All crops are healthy — no care needed.', 'metrics': (0, 0, '-', 0.0, 'Done')}

  r1, cur = farm.robots[0], start
  w, f, b = res_tuple
  frames, full_path, logs = [], [cur], ([header] if header else [])
  steps = cost = 0
  total_ms = 0.0

  def find_seg(src, dst):
    nonlocal total_ms
    if gkey in ('uninformed', 'informed') and algo in REGISTRY[gkey]:
      res, ms = call_path_algo(gkey, algo, PathProblem(farm, src, dst), limit)
      total_ms += ms
      return (res[0], res[3]) if (res and res != 'cutoff') else (None, 0)
    return shortest_path(farm, src, dst)

  def go_station(code, msg):
    nonlocal cur, b, steps, cost
    st = farm.find_station(code)
    pts, sc = find_seg(cur, st) if st else (None, 0)
    if not pts:
      logs.append(f'[WARN] Station {code} unreachable — stopped safely.')
      return False
    cur, steps, cost = st, steps + len(pts) - 1, cost + sc
    full_path.extend(pts[1:])
    for pos in pts[1:]:
      b = max(0, b - 1)
      frames.append({'phase': 'exec', 'pos': pos, 'paths': [(list(full_path), '#10b981')], 'w': w, 'f': f, 'b': b})
    logs.append(msg)
    return True

  for p in pending:
    if p['water'] > r1['max_water'] or p['fert'] > r1['max_fert']:
      logs.append(f"[WARN] {p['id']} exceeds robot capacity — stopped.")
      break
    if w < p['water']:
      if not go_station('W', 'Refilled Water at Station W.'):
        break
      w = r1['max_water']
    if f < p['fert']:
      if not go_station('F', 'Refilled Fertilizer at Station F.'):
        break
      f = r1['max_fert']

    pts, sc = find_seg(cur, p['pos'])
    if not pts:
      logs.append(f"[WARN] Cannot reach {p['id']} — stopped.")
      break
    if b < len(pts) - 1:
      if not go_station('S', 'Recharged Battery at Station S.'):
        break
      b = r1['battery']
      pts, sc = find_seg(cur, p['pos'])
      if not pts:
        break
    cur, steps, cost = p['pos'], steps + len(pts) - 1, cost + sc
    full_path.extend(pts[1:])
    for idx, pos in enumerate(pts[1:]):
      b = max(0, b - 1)
      hit = idx == len(pts) - 2
      if hit:
        w, f = w - p['water'], f - p['fert']
      frames.append({'phase': 'exec', 'pos': pos, 'paths': [(list(full_path), '#10b981')],
                     'w': w, 'f': f, 'b': b, 'cared': p['id'] if hit else None})
    logs.append(f"{p['id']}: {', '.join(farm.get_plant_tasks(p))}")

  for idx, fr in enumerate(frames):
    fr.update(step=idx + 1, total=len(frames), done=idx == len(frames) - 1)
  return {'frames': frames, 'metrics': (steps, cost, '-', total_ms, 'Running'), 'log': '\n'.join(logs)}

def run_local(farm, algo, start, res_tuple, temp_expr='10 - 0.1 * t', beam_k=3):
  """Chạy Nhóm 3 (Local Search) tối ưu thứ tự chăm cây rồi nối chặng animation."""
  pending = farm.get_pending_plants()
  if not pending:
    return {'error': 'All crops are healthy — no care needed.', 'metrics': (0, 0, '-', 0.0, 'Done')}
  prob = OrderProblem(farm, start, pending)
  fn, t0 = REGISTRY['local'][algo], time.perf_counter()
  if algo.upper() in ('SA', 'SIMULATED_ANNEALING', 'SIMULATED ANNEALING'):
    expr = temp_expr.strip() or '10 - 0.1 * t'

    def schedule(t):
      if t > 3000:
        return 0
      try:
        return max(0.0, float(eval(expr, {'__builtins__': None, 'math': math}, {'t': t})))
      except Exception:
        return max(0.0, 10.0 - 0.1 * t)

    res = fn(prob, schedule)
  elif algo.upper() in ('LBS', 'LOCAL_BEAM_SEARCH', 'LOCAL BEAM'):
    res = fn(prob, beam_k)
  else:
    res = fn(prob)
  ms = (time.perf_counter() - t0) * 1000.0
  o0, o1 = prob.initial_state, res[0][-1]
  hdr = f"Before: {'->'.join(o0)} (cost={prob.route_cost(o0)})\nAfter : {'->'.join(o1)} (cost={prob.route_cost(o1)}) [{ms:.2f}ms]"
  out = run_multi_tour(farm, 'local', algo, start, res_tuple, [prob.plant_map[pid] for pid in o1], hdr)
  m = out['metrics']
  out['metrics'] = (m[0], m[1], m[2], ms, m[4])
  return out

def run_csp(farm, algo):
  """Chạy Nhóm 4 (CSP) phân công đa robot và sinh frame cho 3 robot chạy song song."""
  pending = farm.get_pending_plants()
  if not pending:
    return {'assign': {}, 'paths': [], 'summary': 'All crops are healthy — no tasks to assign.',
            'metrics': (0, '-', '-', 0.0, 'Done'), 'log': 'No pending crops.', 'frames': []}
  t0 = time.perf_counter()
  assign = REGISTRY['csp'][algo](AssignCSP(farm.robots, pending))
  ms = (time.perf_counter() - t0) * 1000.0
  if not assign:
    return {'assign': {}, 'paths': [], 'summary': 'No valid allocation (resource overload!).',
            'metrics': (0, '-', '-', ms, 'Unsolvable'), 'log': f'{algo} returned None.', 'frames': []}

  per_robot, paths, summary, total_steps = {}, [], [], 0
  for rb in farm.robots:
    rid, cur = rb['id'], rb['pos']
    mine = [p for p in pending if assign.get(p['id']) == rid]
    pts = [cur]
    for p in mine:
      seg, _ = shortest_path(farm, cur, p['pos'])
      if seg:
        pts.extend(seg[1:])
        cur = p['pos']
    per_robot[rid] = pts
    total_steps += max(0, len(pts) - 1)
    if len(pts) > 1:
      paths.append((pts, ROBOT_COLORS.get(rid, '#10b981')))
    summary.append(f"{rid}: {[p['id'] for p in mine]} (W {sum(p['water'] for p in mine)}/{rb['max_water']}, F {sum(p['fert'] for p in mine)}/{rb['max_fert']})")

  max_len = max((len(v) for v in per_robot.values()), default=1)
  frames = []
  for step in range(max_len):
    pmap = {rid: pts[min(step, len(pts) - 1)] for rid, pts in per_robot.items()}
    cared = [p['id'] for p in pending if pmap.get(assign.get(p['id'])) == p['pos']]
    frames.append({'phase': 'csp', 'pos_map': pmap, 'cared_list': cared,
                   'step': step, 'total': max(1, max_len - 1), 'done': step == max_len - 1})
  return {'assign': assign, 'paths': paths, 'summary': '\n'.join(summary),
          'metrics': (total_steps, total_steps, '-', ms, 'Running'),
          'log': f'{algo} assignment:\n' + '\n'.join(summary), 'frames': frames}

def run_complex(algo, mode, robot_idx, cells, hidden_set, limit=12):
  """Chạy Nhóm 5: AND-OR (thời tiết bất định) hoặc Belief Search (Mù 64 / 1 phần 8)."""
  init_st = (robot_idx, tuple(cells))
  if mode == 2:
    prob, t0 = ComplexCareProblem(init_st), time.perf_counter()
    plan = REGISTRY['complex_env'][algo](prob)
    ms = (time.perf_counter() - t0) * 1000.0
    if not plan or plan == 'failure':
      return {'error': 'AND-OR returned failure.', 'metrics': (0, '-', '-', ms, 'Failure')}
    curr, cur_plan, frames, acts = init_st, plan, [], []
    while cur_plan and not prob.is_goal(curr):
      act, branches = cur_plan[0], cur_plan[1]
      acts.append(act)
      outcomes = prob.results(curr, act)
      curr = random.choice(outcomes)
      note = 'Rain hydrated an extra dry cell!' if len(outcomes) > 1 and curr == outcomes[1] else f'Action: {act}'
      frames.append({'phase': 'complex', 'pos': curr[0], 'cells': list(curr[1]), 'hidden': set(), 'belief_text': note})
      cur_plan = branches.get(curr, [])
    return {'frames': frames, 'metrics': (len(acts), len(acts), '-', ms, 'Running'),
            'log': f"AND-OR Executed: {' -> '.join(acts)}\nPlan: {plan}"}

  blind_b, partial_b = make_care_beliefs(*init_st)
  res, ms = call_path_algo('uninformed', algo, BeliefCareProblem(partial_b if mode == 0 else blind_b), limit)
  if not res or res == 'cutoff':
    return {'error': f'{algo} did not converge on BeliefCareProblem.', 'metrics': (0, '-', '-', ms, 'Failed')}
  b_states, actions, explored, cost = res
  base, curr, frames = ComplexCareProblem(init_st), init_st, []
  for i, act in enumerate(actions):
    if act in base.actions(curr):
      curr = base.result(curr, act)
    frames.append({'phase': 'complex', 'pos': curr[0], 'cells': list(curr[1]),
                   'hidden': set() if i == len(actions) - 1 else set(hidden_set),
                   'belief_text': f'Belief size: {len(b_states[min(i + 1, len(b_states) - 1)])} state(s)'})
  return {'frames': frames, 'metrics': (len(actions), cost, len(explored), ms, 'Running'),
          'log': f"Plan: {' -> '.join(actions)}\nBelief sizes: {' -> '.join(str(len(b)) for b in b_states)}"}

def run_adversarial(farm, algo, r_pos, e_pos, depth=4):
  """Chạy Nhóm 6 (Minimax / Alpha-Beta) tối đa 30 lượt luân phiên MAX và MIN."""
  if not farm.plants:
    return {'error': 'No target crop on map.', 'metrics': (0, '-', '-', 0.0, 'Error')}
  goal = next((p['pos'] for p in farm.plants if p['id'] == 'C2'), farm.plants[0]['pos'])
  prob, fn = AdversarialFarmProblem(farm, r_pos, e_pos, goal), REGISTRY['adversarial'][algo]
  t0, st, frames, nodes, acts = time.perf_counter(), prob.initial_state, [], 0, []
  for _ in range(30):
    for is_max, label in ((True, 'MAX (R1)'), (False, 'MIN (Obstacle)')):
      if prob.is_terminal(st):
        break
      act, val, n = fn(prob, st, depth, is_max)
      nodes += n
      if act is None:
        break
      st = prob.result(st, act, is_max)
      acts.append(f"{'MAX' if is_max else 'MIN'}:{act}")
      frames.append({'phase': 'adv', 'r_pos': st[0], 'e_pos': st[1], 'turn': label, 'eval': val, 'nodes': nodes})
    if prob.is_terminal(st):
      break
  ms = (time.perf_counter() - t0) * 1000.0
  out = 'MAX Won (+100)' if prob.utility(st) == 100 else 'MIN Blocked (-100)' if prob.utility(st) == -100 else 'Draw (30 turns)'
  return {'frames': frames, 'metrics': (len(acts), '-', nodes, ms, out),
          'log': f"{algo} (depth={depth}) -> {out}\nMoves: {' -> '.join(acts)}"}