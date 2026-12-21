"""Giao diện chính Smart Farm AI (nạp main_window.ui + style.qss và phát animation 2 pha)."""
import os
import sys

from PySide6.QtCore import QFile, QIODevice, QTimer
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QApplication, QButtonGroup, QVBoxLayout

from algorithms import REGISTRY
from core import PathProblem
from core.presets import (
    preset_adversarial,
    preset_complex,
    preset_csp,
    preset_local_search,
    preset_pathfinding,
)
from ui import runner
from ui.benchmark_dialog import BenchmarkDialog
from ui.farm_view import FarmView
from ui.plant_dialog import PlantEditDialog

UI_DIR = os.path.dirname(os.path.abspath(__file__))

GROUPS = [
    ('uninformed', '1. Uninformed Search'),
    ('informed', '2. Informed Search'),
    ('local', '3. Local Search'),
    ('csp', '4. Constraint Satisfaction (CSP)'),
    ('complex_env', '5. Complex Environment'),
    ('adversarial', '6. Adversarial Search'),
]

PRESET_ITEMS = [
    ('Preset 1: Pathfinding (Mud + U-Wall)', 'pathfinding', 1),
    ('Preset 2: Local Search (5 Crops)', 'local_search', 2),
    ('Preset 3: Multi-Robot CSP (3 Robots)', 'csp', 3),
    ('Preset 4: Complex 2x2 (AND-OR / Belief)', 'complex', 4),
    ('Preset 5: Adversarial (MAX vs MIN)', 'adversarial', 5),
]


class SmartFarmApp:
  """Lớp điều khiển gọn nhẹ: nối sự kiện từ main_window.ui tới ui/runner.py và FarmView."""

  def __init__(self):
    self.win = self._load_ui()
    qss = os.path.join(UI_DIR, 'style.qss')
    if os.path.isfile(qss):
      with open(qss, 'r', encoding='utf-8') as f:
        self.win.setStyleSheet(f.read())

    # Nhét bản đồ 2D FarmView vào khung trống `mapContainer`
    self.farm_view = FarmView(self.win.mapContainer)
    box = QVBoxLayout(self.win.mapContainer)
    box.setContentsMargins(0, 0, 0, 0)
    box.addWidget(self.farm_view)

    # Trạng thái hiển thị hiện tại
    self.farm = preset_pathfinding()
    self.brush = 'view'
    self.cared_ids, self.csp_assign = set(), {}
    self.explored_shown, self.paths_shown = [], []
    self.robot_pos_map, self.enemy_pos = {}, None
    self.complex_robot, self.complex_init_cells = 0, ['D', 'D', 'C', 'D']
    self.complex_cells, self.complex_hidden = list(self.complex_init_cells), set()
    self.res_water, self.res_fert, self.res_bat = 5, 3, 22

    # Timer phát animation 2 pha (Pha 1 loang Explored -> Pha 2 robot trượt mượt)
    self.timer = QTimer(self.win)
    self.timer.timeout.connect(self._on_tick)
    self.frames, self.frame_idx, self.paused = [], 0, False

    self._setup_controls()
    self._load_preset(0)

  def _load_ui(self):
    qfile = QFile(os.path.join(UI_DIR, 'main_window.ui'))
    if not qfile.open(QIODevice.ReadOnly):
      raise RuntimeError('Cannot open ui/main_window.ui')
    win = QUiLoader().load(qfile)
    qfile.close()
    return win

  def _setup_controls(self):
    w = self.win
    w.comboPreset.addItems([p[0] for p in PRESET_ITEMS])
    w.comboGroup.addItems([g[1] for g in GROUPS])
    w.comboComplexMode.addItems([
        'Partially Observable (8 states)',
        'Sensorless / Blind (64 states)',
        'Nondeterministic Weather (AND-OR)',
    ])
    w.comboDepth.addItems(['Depth = 2', 'Depth = 4', 'Depth = 6'])
    w.comboDepth.setCurrentIndex(1)

    self.brush_group = QButtonGroup(w)
    self.brush_group.setExclusive(True)
    for btn, code in [
        (w.btnBrushView, 'view'), (w.btnBrushWalk, '.'), (w.btnBrushBed, '#'),
        (w.btnBrushMud, '~'), (w.btnBrushPlant, 'plant'), (w.btnBrushRobot, 'robot'),
    ]:
      self.brush_group.addButton(btn)
      btn.clicked.connect(lambda _=False, c=code: setattr(self, 'brush', c))

    w.comboPreset.currentIndexChanged.connect(self._load_preset)
    w.comboGroup.currentIndexChanged.connect(self._on_group_changed)
    w.comboAlgo.currentIndexChanged.connect(self._on_algo_changed)
    w.comboComplexMode.currentIndexChanged.connect(self._on_complex_mode_changed)
    w.btnBenchmark.clicked.connect(self._on_benchmark)
    w.btnOverload.clicked.connect(self._on_overload_toggled)
    w.btnRun.clicked.connect(self._on_run)
    w.btnPause.clicked.connect(self._on_pause)
    w.btnStep.clicked.connect(self._on_step)
    w.btnReset.clicked.connect(lambda: self._load_preset(w.comboPreset.currentIndex()))
    w.sliderSpeed.valueChanged.connect(lambda v: w.lblSpeed.setText(f'{v}ms'))

    self.farm_view.cell_clicked.connect(self._on_cell_clicked)
    self.farm_view.cell_double_clicked.connect(self._on_cell_double_clicked)
    self.farm_view.cell_hovered.connect(self._on_cell_hovered)

  # 1. Đổi Preset, Nhóm AI & đồng bộ điều khiển
  def _group_key(self):
    return GROUPS[self.win.comboGroup.currentIndex()][0]

  def _load_preset(self, idx):
    _, key, default_grp = PRESET_ITEMS[idx]
    self._stop_anim()
    factories = {
        'pathfinding': preset_pathfinding,
        'local_search': preset_local_search,
        'csp': lambda: preset_csp(overload=self.win.btnOverload.isChecked()),
        'complex': preset_complex,
        'adversarial': preset_adversarial,
    }
    self.farm = factories[key]()
    self.complex_init_cells = list(self.farm.complex_zone[1])
    self.win.comboGroup.blockSignals(True)
    self.win.comboGroup.setCurrentIndex(default_grp)
    self.win.comboGroup.blockSignals(False)
    self._reset_state()
    self._on_group_changed(reset_target=True)

  def _reset_state(self):
    self._stop_anim()
    self.frames, self.frame_idx = [], 0
    self.cared_ids.clear()
    self.csp_assign.clear()
    self.explored_shown, self.paths_shown = [], []
    self.robot_pos_map = {r['id']: r['pos'] for r in self.farm.robots}
    self.enemy_pos = self.farm.enemy
    self.complex_robot = self.farm.complex_zone[0]
    self.complex_cells = list(self.complex_init_cells)
    r1 = self.farm.robots[0]
    self.res_water, self.res_fert, self.res_bat = r1['max_water'], r1['max_fert'], r1['battery']
    self._update_bars(self.res_water, self.res_fert, self.res_bat)
    self.win.lblCrops.setText(f"Allowed crops: {', '.join(r1.get('allowed_crops', []))}")
    self._set_metrics(0, 0, '-', 0.0, 'Ready')

  def _on_group_changed(self, _idx=None, reset_target=False):
    self._reset_state()
    w, gkey = self.win, self._group_key()
    reg_key = 'complex_env' if (gkey == 'complex_env' and w.comboComplexMode.currentIndex() == 2) else ('uninformed' if gkey == 'complex_env' else gkey)
    w.comboAlgo.blockSignals(True)
    w.comboAlgo.clear()
    names = list(REGISTRY[reg_key].keys())
    w.comboAlgo.addItems(names if names else ['(No algorithm registered yet)'])
    w.comboAlgo.blockSignals(False)

    is_path = gkey in ('uninformed', 'informed')
    w.lblTarget.setVisible(is_path)
    w.comboTarget.setVisible(is_path)
    w.chkExplored.setVisible(is_path)
    w.brushBar.setVisible(gkey != 'complex_env')
    if is_path:
      self._populate_targets(default='plant:C2' if reset_target else None)

    hud_pages = {
        'uninformed': (0, '2. Resource Monitor (R1)'), 'informed': (0, '2. Resource Monitor (R1)'),
        'local': (0, '2. Resource Monitor (R1)'), 'csp': (1, '2. Multi-Robot Allocation (CSP)'),
        'complex_env': (2, '2. Belief State & Weather (2×2)'), 'adversarial': (3, '2. Adversarial MAX vs. MIN'),
    }
    p_idx, title = hud_pages[gkey]
    w.hudStack.setCurrentIndex(p_idx)
    w.lblHudTitle.setText(title)
    self._sync_params()
    if gkey == 'complex_env':
      self._on_complex_mode_changed()
    else:
      self._redraw()

  def _populate_targets(self, default=None):
    w = self.win
    prev = default or w.comboTarget.currentData() or 'plant:C2'
    w.comboTarget.clear()
    for p in self.farm.get_pending_plants():
      tag = ' [High Priority]' if p.get('priority', 1) >= 3 else ''
      w.comboTarget.addItem(f"{p['id']}: {p['crop_type']}{tag}", f"plant:{p['id']}")
    w.comboTarget.addItem('All Pending Crops (By Priority)', 'all')
    w.comboTarget.addItem('Station W (Refill Water)', 'station:W')
    w.comboTarget.addItem('Station F (Refill Fertilizer)', 'station:F')
    w.comboTarget.addItem('Station S (Recharge Battery)', 'station:S')
    idx = w.comboTarget.findData(prev)
    w.comboTarget.setCurrentIndex(idx if idx >= 0 else 0)

  def _sync_params(self):
    w, name = self.win, self.win.comboAlgo.currentText().upper()
    s_lim, s_tmp, s_k = 'DLS' in name, name in ('SA', 'SIMULATED_ANNEALING'), name in ('LBS', 'LOCAL_BEAM_SEARCH')
    for widget, vis in [(w.lblLimit, s_lim), (w.spinLimit, s_lim), (w.lblTemp, s_tmp), (w.editTemp, s_tmp), (w.lblBeamK, s_k), (w.spinBeamK, s_k)]:
      widget.setVisible(vis)
    w.paramBar.setVisible(s_lim or s_tmp or s_k)

  def _on_algo_changed(self):
    self._reset_state()
    self._sync_params()
    self._redraw()

  def _on_complex_mode_changed(self):
    self._reset_state()
    w, mode = self.win, self.win.comboComplexMode.currentIndex()
    names = list(REGISTRY['complex_env' if mode == 2 else 'uninformed'].keys())
    w.comboAlgo.blockSignals(True)
    w.comboAlgo.clear()
    w.comboAlgo.addItems(names if names else ['(No algorithm registered yet)'])
    w.comboAlgo.blockSignals(False)
    self._sync_params()
    notes = [
        ({i for i in range(4) if i != self.complex_robot}, 'Initial belief: 8 states (Partially Observable)', 'Reads initial sensor to narrow 64 -> 8 states.'),
        ({0, 1, 2, 3}, 'Initial belief: 64 states (Sensorless)', 'No sensors: conformant plan converges all 64 states.'),
        (set(), 'Nondeterministic weather (AND-OR Tree)', 'Care may trigger rain hydrating an extra dry cell.'),
    ]
    self.complex_hidden, cnt_txt, note_txt = notes[mode]
    w.lblBeliefCount.setText(cnt_txt)
    w.lblComplexNote.setText(note_txt)
    w.txtLog.clear()
    self._redraw()

  def _on_overload_toggled(self):
    self.farm = preset_csp(overload=self.win.btnOverload.isChecked())
    self._reset_state()
    self._redraw()

  # 2. Tương tác chuột chỉnh bản đồ & Hover Inspector
  def _on_cell_clicked(self, r, c):
    if self.timer.isActive():
      return
    if self._group_key() == 'complex_env':
      idx = r * 2 + c
      self.complex_cells[idx] = 'C' if self.complex_cells[idx] == 'D' else 'D'
      self.complex_init_cells = list(self.complex_cells)
      self._redraw()
      return
    if self.brush == 'view':
      return
    if self.brush == 'robot':
      if self.farm.passable(r, c):
        self.farm.robots[0]['pos'] = self.robot_pos_map['R1'] = (r, c)
    elif self.brush == 'plant':
      old = next((p for p in self.farm.plants if p['pos'] == (r, c)), None)
      if old:
        self.farm.plants.remove(old)
      elif self.farm.grid[r][c] == '.':
        used = {p['id'] for p in self.farm.plants}
        nid = next(f'C{i}' for i in range(1, 99) if f'C{i}' not in used)
        self.farm.plants.append({
            'id': nid, 'pos': (r, c), 'zone': 'Zone A',
            'crop_type': 'Tomato', 'growth_stage': 'Growing', 'moisture': 25,
            'has_pest': False, 'need_check': False, 'water': 1, 'fert': 1, 'care_time': 2, 'priority': 2,
        })
      self._populate_targets()
    else:
      occupied = any(rb['pos'] == (r, c) for rb in self.farm.robots) or (r, c) == self.enemy_pos
      if occupied or self.farm.grid[r][c] in ('W', 'F', 'S'):
        return
      if self.brush == '#' and any(p['pos'] == (r, c) for p in self.farm.plants):
        return
      self.farm.grid[r][c] = self.brush
    self.explored_shown, self.paths_shown = [], []
    self._redraw()

  def _on_cell_double_clicked(self, r, c):
    if self._group_key() == 'complex_env' or self.timer.isActive():
      return
    plant = next((p for p in self.farm.plants if p['pos'] == (r, c)), None)
    if plant:
      dlg = PlantEditDialog(plant, self.win)
      if dlg.exec():
        dlg.apply_to(plant)
        self.cared_ids.discard(plant['id'])
        self._populate_targets()
        self._redraw()

  def _on_cell_hovered(self, r, c):
    if self._group_key() == 'complex_env':
      idx = r * 2 + c
      txt = 'Hidden (Belief State)' if idx in self.complex_hidden else ('Dry' if self.complex_cells[idx] == 'D' else 'Clean')
      self.win.lblHover.setText(f'Sub-zone 2×2 — K{idx}: {txt}')
      return
    p = next((x for x in self.farm.plants if x['pos'] == (r, c)), None)
    if p:
      pri = {1: 'Low', 2: 'Medium', 3: 'High'}.get(p.get('priority', 1), 'Low')
      self.win.lblHover.setText(
          f"({r},{c}) | {p.get('zone')} · {p['id']}: {p['crop_type']} ({p.get('growth_stage')}) | "
          f"Moisture: {p.get('moisture')}% | Pest: {'Yes' if p.get('has_pest') else 'No'} | "
          f"Need: {p['water']}W,{p['fert']}F | Priority: {pri}"
      )
      return
    desc = {'.': 'Walkway (cost=1)', '#': 'Crop Bed & Pipe (impassable)', '~': 'Muddy Soil (cost=2)',
            'W': 'Water Station (W)', 'F': 'Fertilizer Shed (F)', 'S': 'Solar Charger (S)'}
    self.win.lblHover.setText(f"Cell ({r},{c}) | {desc.get(self.farm.grid[r][c], 'Walkway')}")

  # 3. Nối nút Run & Benchmark tới ui/runner.py
  def _on_run(self):
    self._stop_anim()
    w, gkey, algo = self.win, self._group_key(), self.win.comboAlgo.currentText()
    if algo.startswith('('):
      w.txtLog.setPlainText(f'No algorithm registered in [{gkey}] yet.\nRegister functions in algorithms/__init__.py.')
      return

    if gkey in ('uninformed', 'informed'):
      tgt = w.comboTarget.currentData() or 'plant:C2'
      if tgt == 'all':
        self._reset_state()
        res_tuple = (self.res_water, self.res_fert, self.res_bat)
        out = runner.run_multi_tour(self.farm, gkey, algo, self.robot_pos_map['R1'], res_tuple, limit=w.spinLimit.value())
      else:
        kind, val = tgt.split(':', 1)
        goal = self.farm.find_station(val) if kind == 'station' else next((p['pos'] for p in self.farm.plants if p['id'] == val), None)
        if goal and self.robot_pos_map['R1'] == goal and self.farm.robots[0]['pos'] != goal:
          self._reset_state()
        res_tuple = (self.res_water, self.res_fert, self.res_bat)
        out = runner.run_single_path(self.farm, gkey, algo, self.robot_pos_map['R1'], tgt, res_tuple, w.chkExplored.isChecked(), w.spinLimit.value())
    elif gkey == 'local':
      self._reset_state()
      out = runner.run_local(self.farm, algo, self.robot_pos_map['R1'], (self.res_water, self.res_fert, self.res_bat), w.editTemp.text(), w.spinBeamK.value())
    elif gkey == 'csp':
      self._reset_state()
      out = runner.run_csp(self.farm, algo)
      self.csp_assign, self.paths_shown, self.cared_ids = out['assign'], out['paths'], set()
      w.lblCspSummary.setText(out['summary'])
    elif gkey == 'complex_env':
      self._reset_state()
      out = runner.run_complex(algo, w.comboComplexMode.currentIndex(), self.complex_robot, self.complex_cells, self.complex_hidden, w.spinLimit.value())
    else:
      self._reset_state()
      depth = [2, 4, 6][w.comboDepth.currentIndex()]
      out = runner.run_adversarial(self.farm, algo, self.robot_pos_map['R1'], self.enemy_pos, depth)

    self._set_metrics(*out['metrics'])
    if 'error' in out:
      w.txtLog.setPlainText(out['error'])
      self._redraw()
      return
    w.txtLog.setPlainText(out['log'])
    self._start_frames(out['frames'])

  def _on_benchmark(self):
    tgt = self.win.comboTarget.currentData() or 'plant:C2'
    if tgt.startswith('station:'):
      goal = self.farm.find_station(tgt.split(':')[1])
    elif tgt.startswith('plant:'):
      pid = tgt.split(':')[1]
      goal = next((p['pos'] for p in self.farm.plants if p['id'] == pid), (2, 4))
    else:
      goal = next((p['pos'] for p in self.farm.plants if p['id'] == 'C2'), (2, 4))
    prob = PathProblem(self.farm, self.farm.robots[0]['pos'], goal)
    rows = []
    for gkey in ('uninformed', 'informed'):
      for name in REGISTRY[gkey]:
        res, ms = runner.call_path_algo(gkey, name, prob, self.win.spinLimit.value())
        rows.append((name, gkey, '-', '-', '-', f'{ms:.2f}', 'Cutoff/None') if (not res or res == 'cutoff')
                    else (name, gkey, len(res[1]), res[3], len(res[2]), f'{ms:.2f}', 'OK'))
    if not rows:
      rows.append(('(None)', '-', '-', '-', '-', '-', 'Register algorithms in algorithms/__init__.py'))
    BenchmarkDialog(rows, parent=self.win).exec()

  # 4. Phát Animation 2 pha & cập nhật hiển thị
  def _start_frames(self, frames):
    self._stop_anim()
    self.frames, self.frame_idx = frames, 0
    if not frames:
      self._redraw()
      return
    self._apply_frame(frames[0])
    self.timer.start(40 if frames[0]['phase'] == 'search' else self.win.sliderSpeed.value())

  def _stop_anim(self):
    self.timer.stop()
    self.paused = False
    self.win.btnPause.setText('Pause')

  def _on_tick(self):
    if self.paused:
      return
    self.frame_idx += 1
    if self.frame_idx >= len(self.frames):
      self._stop_anim()
      self.win.lblPhase.setText('Done')
      return
    fr = self.frames[self.frame_idx]
    self._apply_frame(fr)
    self.timer.setInterval(40 if fr['phase'] == 'search' else self.win.sliderSpeed.value())

  def _apply_frame(self, fr):
    ph = fr['phase']
    if ph == 'search':
      self.explored_shown, self.paths_shown = fr['explored'], []
      self.win.lblPhase.setText(f"Exploring {len(self.explored_shown)}/{fr['total']}")
      self._redraw()
    elif ph == 'exec':
      self.explored_shown = fr.get('explored', self.explored_shown)
      self.paths_shown = fr.get('paths', self.paths_shown)
      if fr.get('cared'):
        self.cared_ids.add(fr['cared'])
      self.res_water, self.res_fert, self.res_bat = fr['w'], fr['f'], fr['b']
      self._update_bars(self.res_water, self.res_fert, self.res_bat)
      prev = self.robot_pos_map.get('R1')
      self.win.lblPhase.setText('Done' if fr.get('done') else f"Step {fr['step']}/{fr['total']}")
      self._redraw()
      self.robot_pos_map['R1'] = fr['pos']
      if prev and prev != fr['pos']:
        self.farm_view.glide_robot('R1', fr['pos'][0], fr['pos'][1], self.win.sliderSpeed.value())
      else:
        self._redraw()
    elif ph == 'csp':
      prev = dict(self.robot_pos_map)
      self.cared_ids.update(fr.get('cared_list', []))
      self.win.lblPhase.setText('Done' if fr.get('done') else f"CSP Step {fr['step']}/{fr['total']}")
      self._redraw()
      self.robot_pos_map = dict(fr['pos_map'])
      for rid, npos in self.robot_pos_map.items():
        if prev.get(rid) != npos:
          self.farm_view.glide_robot(rid, npos[0], npos[1], self.win.sliderSpeed.value())
    elif ph == 'complex':
      self.complex_robot, self.complex_cells, self.complex_hidden = fr['pos'], fr['cells'], fr['hidden']
      self.win.lblBeliefCount.setText(fr['belief_text'])
      self._redraw()
    elif ph == 'adv':
      pr, pe = self.robot_pos_map.get('R1'), self.enemy_pos
      self.win.lblAdvTurn.setText(f"Turn: {fr['turn']}")
      self.win.lblAdvEval.setText(f"EVAL: {fr['eval']}")
      self.win.lblAdvNodes.setText(f"Nodes visited: {fr['nodes']}")
      self._redraw()
      self.robot_pos_map['R1'], self.enemy_pos = fr['r_pos'], fr['e_pos']
      if pr != fr['r_pos']:
        self.farm_view.glide_robot('R1', fr['r_pos'][0], fr['r_pos'][1], self.win.sliderSpeed.value())
      if pe != fr['e_pos']:
        self.farm_view.glide_robot('MIN', fr['e_pos'][0], fr['e_pos'][1], self.win.sliderSpeed.value())

  def _on_pause(self):
    if self.frames:
      self.paused = not self.paused
      self.win.btnPause.setText('Resume' if self.paused else 'Pause')

  def _on_step(self):
    if not self.frames:
      self._on_run()
      if not self.frames:
        return
      self.paused = True
      self.win.btnPause.setText('Resume')
      return
    self.paused = True
    self.win.btnPause.setText('Resume')
    if self.frame_idx + 1 < len(self.frames):
      self.frame_idx += 1
      self._apply_frame(self.frames[self.frame_idx])

  def _update_bars(self, w, f, b):
    r1 = self.farm.robots[0]
    for bar, mx, val in [(self.win.barWater, r1['max_water'], w), (self.win.barFert, r1['max_fert'], f), (self.win.barBat, r1['battery'], b)]:
      bar.setMaximum(mx)
      bar.setValue(min(val, mx))

  def _set_metrics(self, steps, cost, explored, ms, phase):
    self.win.lblSteps.setText(f'Steps: {steps}')
    self.win.lblCost.setText(f'Cost: {cost}')
    self.win.lblExplored.setText(f'Explored: {explored}')
    self.win.lblTime.setText(f'Time: {ms:.2f} ms')
    self.win.lblPhase.setText(phase)

  def _redraw(self):
    gkey = self._group_key()
    if gkey == 'complex_env':
      self.farm_view.render_complex_2x2(self.complex_robot, self.complex_cells, self.complex_hidden)
    else:
      self.farm_view.render_farm_8x8(
          self.farm, explored=self.explored_shown, paths=self.paths_shown,
          csp_assign=self.csp_assign if gkey == 'csp' else None, cared_ids=self.cared_ids,
          robot_positions=self.robot_pos_map, show_all_robots=(gkey == 'csp'),
          enemy_pos=self.enemy_pos if gkey == 'adversarial' else None,
      )

  def show(self):
    self.win.show()

def run_app():
  app = QApplication.instance() or QApplication(sys.argv)
  ctrl = SmartFarmApp()
  ctrl.show()
  sys.exit(app.exec())