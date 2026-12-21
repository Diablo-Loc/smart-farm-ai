"""Widget bản đồ nông trại 2D (8x8 và 2x2) dùng QGraphicsView + bộ ảnh PNG trong assets/."""
import os

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QGraphicsPathItem,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
)

ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets'
)

ROBOT_COLORS = {
    'R1': '#0284c7',
    'R2': '#ea580c',
    'R3': '#7c3aed',
    'MIN': '#dc2626',
}

class FarmView(QGraphicsView):
  """Hiển thị bản đồ 2D top-down, tô vùng Explored, vẽ đường đi nét đứt và trượt mượt robot."""

  cell_clicked = Signal(int, int)
  cell_double_clicked = Signal(int, int)
  cell_hovered = Signal(int, int)

  def __init__(self, parent=None):
    super().__init__(parent)
    self.scene = QGraphicsScene(self)
    self.setScene(self.scene)
    self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    self.setMouseTracking(True)

    self.grid_size = 8
    self.cell_px = 64
    self.sprites = self._load_sprites()
    self._robot_items = {}      # {robot_id: QGraphicsPixmapItem}
    self._active_anims = []     # Giữ tham chiếu animation để Qt không tự hủy giữa chừng

  def _load_sprites(self):
    """Tải toàn bộ file PNG trong thư mục assets/ vào dictionary."""
    loaded = {}
    if not os.path.isdir(ASSETS_DIR):
      return loaded
    for fname in os.listdir(ASSETS_DIR):
      if fname.endswith('.png'):
        key = os.path.splitext(fname)[0]
        loaded[key] = QPixmap(os.path.join(ASSETS_DIR, fname))
    return loaded

  def _pix(self, key, size):
    pm = self.sprites.get(key)
    if not pm or pm.isNull():
      return QPixmap(size, size)
    return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

  def _cell_from_event(self, event):
    pt = self.mapToScene(event.position().toPoint())
    c = int(pt.x() // self.cell_px)
    r = int(pt.y() // self.cell_px)
    if 0 <= r < self.grid_size and 0 <= c < self.grid_size:
      return r, c
    return None

  def mousePressEvent(self, event):
    cell = self._cell_from_event(event)
    if cell is not None and event.button() == Qt.LeftButton:
      self.cell_clicked.emit(cell[0], cell[1])
    super().mousePressEvent(event)

  def mouseDoubleClickEvent(self, event):
    cell = self._cell_from_event(event)
    if cell is not None and event.button() == Qt.LeftButton:
      self.cell_double_clicked.emit(cell[0], cell[1])
    super().mouseDoubleClickEvent(event)

  def mouseMoveEvent(self, event):
    cell = self._cell_from_event(event)
    if cell is not None:
      self.cell_hovered.emit(cell[0], cell[1])
    super().mouseMoveEvent(event)

  def resizeEvent(self, event):
    super().resizeEvent(event)
    self.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)

  # Vẽ toàn bộ bản đồ 8x8 (dùng cho Nhóm 1, 2, 3, 4 và 6)
  def render_farm_8x8(
      self,
      farm,
      explored=None,
      paths=None,
      csp_assign=None,
      cared_ids=None,
      robot_positions=None,
      show_all_robots=False,
      enemy_pos=None,
  ):
    """Vẽ lại toàn bộ các lớp: địa hình -> Explored -> đường nét đứt -> cây -> robot."""
    self.grid_size = farm.rows
    self.cell_px = 64
    self._stop_anims()
    self.scene.clear()
    self._robot_items.clear()

    total_px = self.grid_size * self.cell_px
    self.scene.setSceneRect(0, 0, total_px, total_px)

    explored = set(explored or [])
    cared_ids = set(cared_ids or [])
    csp_assign = csp_assign or {}
    plant_by_pos = {p['pos']: p for p in farm.plants}

    # Lớp 0 & 1: Nền địa hình + vùng Explored (màu xanh mờ)
    tile_map = {
        '.': 'tile_walk',
        '#': 'tile_bed',
        '~': 'tile_mud',
        'W': 'station_w',
        'F': 'station_f',
        'S': 'station_s',
    }
    for r in range(farm.rows):
      for c in range(farm.cols):
        x, y = c * self.cell_px, r * self.cell_px
        code = farm.grid[r][c]
        item = QGraphicsPixmapItem(self._pix(tile_map.get(code, 'tile_walk'), self.cell_px))
        item.setPos(x, y)
        item.setZValue(0)
        self.scene.addItem(item)

        # Đường kẻ ô mỏng
        border = QGraphicsRectItem(x, y, self.cell_px, self.cell_px)
        border.setPen(QPen(QColor(114, 92, 58, 55), 1))
        border.setZValue(1)
        self.scene.addItem(border)

        if (r, c) in explored:
          tint = QGraphicsRectItem(x + 1, y + 1, self.cell_px - 2, self.cell_px - 2)
          tint.setBrush(QBrush(QColor(14, 165, 233, 80)))
          tint.setPen(QPen(QColor(14, 165, 233, 140), 1))
          tint.setZValue(2)
          self.scene.addItem(tint)

    # Lớp 2: Vẽ các đường đi nét đứt (paths = [(list_coords, hex_color), ...])
    for coords, color_hex in (paths or []):
      if len(coords) < 2:
        continue
      path = QPainterPath()
      r0, c0 = coords[0]
      path.moveTo(c0 * self.cell_px + self.cell_px / 2, r0 * self.cell_px + self.cell_px / 2)
      for r, c in coords[1:]:
        path.lineTo(c * self.cell_px + self.cell_px / 2, r * self.cell_px + self.cell_px / 2)
      pen = QPen(QColor(color_hex), 4, Qt.DashLine, Qt.RoundCap, Qt.RoundJoin)
      p_item = QGraphicsPathItem(path)
      p_item.setPen(pen)
      p_item.setZValue(3)
      self.scene.addItem(p_item)

    # Lớp 3: Cây trồng + viền ưu tiên / viền phân công CSP + badge trạng thái
    crop_sprite_map = {
        'Tomato': 'crop_tomato',
        'Lettuce': 'crop_lettuce',
        'Melon': 'crop_melon',
    }
    for (r, c), plant in plant_by_pos.items():
      x, y = c * self.cell_px, r * self.cell_px
      pad = 5
      sp_key = crop_sprite_map.get(plant.get('crop_type'), 'crop_tomato')
      p_img = QGraphicsPixmapItem(self._pix(sp_key, self.cell_px - 2 * pad))
      p_img.setPos(x + pad, y + pad)
      p_img.setZValue(4)
      self.scene.addItem(p_img)

      is_done = plant['id'] in cared_ids or not farm.plant_needs_care(plant)
      # Viền màu theo robot CSP hoặc viền đỏ nếu cây ưu tiên cao chưa chăm
      assigned_rid = csp_assign.get(plant['id'])
      if assigned_rid:
        ring = QGraphicsRectItem(x + 2, y + 2, self.cell_px - 4, self.cell_px - 4)
        ring.setPen(QPen(QColor(ROBOT_COLORS.get(assigned_rid, '#10b981')), 3.5))
        ring.setZValue(5)
        self.scene.addItem(ring)
      elif plant.get('priority', 1) >= 3 and not is_done:
        ring = QGraphicsRectItem(x + 2, y + 2, self.cell_px - 4, self.cell_px - 4)
        ring.setPen(QPen(QColor('#ef4444'), 3))
        ring.setZValue(5)
        self.scene.addItem(ring)

      # Badge góc trên phải biểu thị tình trạng cây
      if is_done:
        b_key = 'badge_done'
      elif plant.get('has_pest'):
        b_key = 'badge_pest'
      elif plant.get('water', 0) > 0:
        b_key = 'badge_water'
      elif plant.get('fert', 0) > 0:
        b_key = 'badge_fert'
      else:
        b_key = 'badge_check'
      badge = QGraphicsPixmapItem(self._pix(b_key, 20))
      badge.setPos(x + self.cell_px - 22, y + 2)
      badge.setZValue(6)
      self.scene.addItem(badge)

      # Nhãn mã cây C1..C5 ở góc dưới trái
      tag_bg = QGraphicsRectItem(x + 4, y + self.cell_px - 18, 22, 14)
      tag_bg.setBrush(QBrush(QColor(15, 23, 42, 210)))
      tag_bg.setPen(Qt.NoPen)
      tag_bg.setZValue(6)
      self.scene.addItem(tag_bg)
      lbl = QGraphicsTextItem(plant['id'])
      lbl.setDefaultTextColor(QColor('#ffffff'))
      lbl.setFont(QFont('Segoe UI', 8, QFont.Bold))
      lbl.setPos(x + 5, y + self.cell_px - 21)
      lbl.setZValue(7)
      self.scene.addItem(lbl)

    # Lớp 4: Robot (R1 hoặc cả R1..R3) & Tác nhân cản trở MIN (Nhóm 6)
    pos_override = robot_positions or {}
    robots_to_draw = farm.robots if show_all_robots else farm.robots[:1]
    for rb in robots_to_draw:
      rid = rb['id']
      rr, rc = pos_override.get(rid, rb['pos'])
      self._add_robot_item(rid, f"robot_{rid.lower()}", rr, rc)

    if enemy_pos is not None:
      self._add_robot_item('MIN', 'robot_enemy', enemy_pos[0], enemy_pos[1])

    self.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)

  # Vẽ khu vực nhà kính con 2x2 (dùng cho Nhóm 5: AND-OR & Belief)
  def render_complex_2x2(self, robot_idx, cells, hidden_indices=None):
    """Vẽ 4 ô nhà kính 2x2, mây mờ '?' cho ô khuất cảm biến và robot R1."""
    self.grid_size = 2
    self.cell_px = 180
    self._stop_anims()
    self.scene.clear()
    self._robot_items.clear()

    total_px = 2 * self.cell_px
    self.scene.setSceneRect(0, 0, total_px, total_px)
    hidden_indices = set(hidden_indices or [])

    for i in range(4):
      r, c = divmod(i, 2)
      x, y = c * self.cell_px, r * self.cell_px

      bg = QGraphicsPixmapItem(self._pix('tile_walk', self.cell_px))
      bg.setPos(x, y)
      bg.setZValue(0)
      self.scene.addItem(bg)

      # Cây trong ô (K0..K3)
      is_hidden = i in hidden_indices
      crop_key = 'crop_tomato' if i % 2 == 0 else 'crop_lettuce'
      c_img = QGraphicsPixmapItem(self._pix(crop_key, 92))
      c_img.setPos(x + 44, y + 48)
      c_img.setZValue(2)
      self.scene.addItem(c_img)

      if is_hidden:
        # Lớp sương mù '?' che kín trạng thái Dry/Clean khi cảm biến bị mù
        fog = QGraphicsRectItem(x + 2, y + 2, self.cell_px - 4, self.cell_px - 4)
        fog.setBrush(QBrush(QColor(30, 41, 59, 225)))
        fog.setPen(Qt.NoPen)
        fog.setZValue(5)
        self.scene.addItem(fog)
        lbl = QGraphicsTextItem(f'K{i} (Hidden)')
        lbl.setDefaultTextColor(QColor('#e2e8f0'))
        lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
        lbl.setPos(x + 12, y + 10)
        lbl.setZValue(6)
        self.scene.addItem(lbl)
        q_lbl = QGraphicsTextItem('?')
        q_lbl.setDefaultTextColor(QColor('#f8fafc'))
        q_lbl.setFont(QFont('Segoe UI', 44, QFont.Bold))
        q_lbl.setPos(x + 74, y + 54)
        q_lbl.setZValue(6)
        self.scene.addItem(q_lbl)
      else:
        b_key = 'badge_done' if cells[i] == 'C' else 'badge_water'
        b_img = QGraphicsPixmapItem(self._pix(b_key, 34))
        b_img.setPos(x + self.cell_px - 44, y + 10)
        b_img.setZValue(4)
        self.scene.addItem(b_img)
        lbl = QGraphicsTextItem(f"K{i} ({'Clean' if cells[i] == 'C' else 'Dry'})")
        lbl.setDefaultTextColor(QColor('#0f172a'))
        lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
        lbl.setPos(x + 12, y + 10)
        lbl.setZValue(4)
        self.scene.addItem(lbl)

      border = QGraphicsRectItem(x, y, self.cell_px, self.cell_px)
      border.setPen(QPen(QColor('#6b4f35'), 3))
      border.setZValue(10)
      self.scene.addItem(border)

    # Vẽ R1 kích thước 64px sắc nét ở góc dưới trái ô để không che chữ và cây
    rr, rc = divmod(robot_idx, 2)
    r_item = QGraphicsPixmapItem(self._pix('robot_r1', 64))
    r_item.setPos(rc * self.cell_px + 14, rr * self.cell_px + self.cell_px - 76)
    r_item.setZValue(8)
    self.scene.addItem(r_item)
    self._robot_items['R1'] = r_item
    self.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)

  # Trượt mượt robot giữa 2 ô (Smooth Glide)
  def _add_robot_item(self, robot_id, sprite_key, r, c):
    size = int(self.cell_px * 0.82)
    offset = (self.cell_px - size) / 2
    item = QGraphicsPixmapItem(self._pix(sprite_key, size))
    item.setPos(c * self.cell_px + offset, r * self.cell_px + offset)
    item.setZValue(7)
    self.scene.addItem(item)
    self._robot_items[robot_id] = item

  def glide_robot(self, robot_id, target_r, target_c, duration_ms=220):
    """Trượt mượt sprite của `robot_id` từ vị trí hiện tại tới ô (target_r, target_c)."""
    item = self._robot_items.get(robot_id)
    if item is None:
      return
    size = int(self.cell_px * 0.82)
    offset = (self.cell_px - size) / 2
    end_pt = QPointF(target_c * self.cell_px + offset, target_r * self.cell_px + offset)
    start_pt = item.pos()
    if start_pt == end_pt:
      return

    anim = QVariantAnimation(self)
    anim.setDuration(max(60, min(duration_ms, 300)))
    anim.setStartValue(start_pt)
    anim.setEndValue(end_pt)
    anim.valueChanged.connect(item.setPos)
    anim.finished.connect(lambda: self._active_anims.remove(anim) if anim in self._active_anims else None)
    self._active_anims.append(anim)
    anim.start()

  def _stop_anims(self):
    for a in list(self._active_anims):
      a.stop()
    self._active_anims.clear()