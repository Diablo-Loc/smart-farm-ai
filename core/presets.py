"""5 kịch bản bản đồ mẫu chuẩn cho 6 nhóm thuật toán AI (T11)."""

from core.problems import FarmMap

# Bản đồ 8x8 chuẩn:
# - Lối ngắn cột 3 có 3 ô bùn '~': từ R1=(6,0) tới C2=(2,4) tốn 8 bước, chi phí 11 (BFS chọn)
# - Lối vòng hàng 1 sạch toàn '.': tốn 10 bước, chi phí 10 (UCS và A* chọn; A* duyệt ít ô hơn UCS)
DEFAULT_GRID_8X8 = [
    ['.', '.', '.', '.', '.', '.', 'W', '.'],
    ['.', '.', '.', '.', '.', '#', '.', '.'],
    ['.', '#', '#', '.', '.', '.', '.', '.'],
    ['.', '#', '#', '~', '#', '#', '.', '.'],
    ['.', '.', '#', '~', '.', '.', 'F', '.'],
    ['.', '#', '.', '~', '#', '#', '.', '.'],
    ['.', 'S', '.', '.', '.', '.', '.', '.'],
    ['.', '.', '.', '.', '.', '.', '.', '.'],
]

DEFAULT_PLANTS = [
    {
        'id': 'C1',
        'pos': (0, 7),
        'zone': 'Zone A',
        'crop_type': 'Lettuce',
        'growth_stage': 'Growing',
        'moisture': 30,
        'has_pest': False,
        'need_check': False,
        'water': 2,
        'fert': 0,
        'care_time': 2,
        'priority': 2,
    },
    {
        'id': 'C2',
        'pos': (2, 4),
        'zone': 'Zone A',
        'crop_type': 'Tomato',
        'growth_stage': 'Fruiting',
        'moisture': 20,
        'has_pest': True,       # Có sâu bệnh -> ưu tiên cao nhất (priority = 3)
        'need_check': False,
        'water': 2,
        'fert': 1,
        'care_time': 3,
        'priority': 3,
    },
    {
        'id': 'C3',
        'pos': (6, 7),          # Đặt tại (6,7) để không đè lên tác nhân MIN=(7,7)
        'zone': 'Zone B',
        'crop_type': 'Melon',
        'growth_stage': 'Flowering',
        'moisture': 55,
        'has_pest': False,
        'need_check': False,
        'water': 1,
        'fert': 2,
        'care_time': 2,
        'priority': 2,
    },
    {
        'id': 'C4',
        'pos': (7, 5),
        'zone': 'Zone B',
        'crop_type': 'Lettuce',
        'growth_stage': 'Seedling',
        'moisture': 45,
        'has_pest': False,
        'need_check': True,     # Cây chỉ cần ghé đo độ ẩm đất
        'water': 0,
        'fert': 0,
        'care_time': 1,
        'priority': 1,
    },
    {
        'id': 'C5',
        'pos': (7, 1),
        'zone': 'Zone C',
        'crop_type': 'Tomato',
        'growth_stage': 'Mature',
        'moisture': 75,
        'has_pest': False,
        'need_check': False,
        'water': 0,
        'fert': 0,
        'care_time': 0,
        'priority': 1,
        # Cây khỏe mạnh (không có nhu cầu chăm sóc) -> hệ thống tự bỏ qua
    },
]

DEFAULT_ROBOTS = [
    {
        'id': 'R1',
        'pos': (6, 0),
        'max_water': 5,
        'max_fert': 3,
        'battery': 22,
        'max_time': 8,
        'allowed_crops': ['Tomato', 'Lettuce'],
    },
    {
        'id': 'R2',
        'pos': (6, 4),
        'max_water': 4,
        'max_fert': 3,
        'battery': 20,
        'max_time': 8,
        'allowed_crops': ['Melon', 'Lettuce'],
    },
    {
        'id': 'R3',
        'pos': (0, 0),
        'max_water': 4,
        'max_fert': 2,
        'battery': 20,
        'max_time': 8,
        'allowed_crops': ['Tomato', 'Melon'],
    },
]


def preset_pathfinding():
  """Preset 1 (Nhóm 1 & 2): Lộ rõ BFS (8 bước, cost 11) khác UCS/A* (10 bước, cost 10)."""
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, DEFAULT_ROBOTS, enemy=(7, 7))


def preset_local_search():
  """Preset 2 (Nhóm 3): Bật nhu cầu cho cả 5 cây nằm rải rác ở 3 khu vực để tối ưu thứ tự."""
  plants = [dict(p) for p in DEFAULT_PLANTS]
  plants[4]['water'] = 1
  plants[4]['fert'] = 1
  plants[4]['care_time'] = 2
  return FarmMap(DEFAULT_GRID_8X8, plants, DEFAULT_ROBOTS, enemy=(7, 7))


def preset_csp(overload=False):
  """Preset 3 (Nhóm 4): Chia đều 4 cây cho cả 3 robot; bật overload=True để test ca vô nghiệm."""
  robots = [dict(r) for r in DEFAULT_ROBOTS]
  if overload:
    for r in robots:
      r['max_water'] = 1
      r['battery'] = 6
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, robots, enemy=(7, 7))


def preset_complex():
  """Preset 4 (Nhóm 5): Khu vực nhà kính con 2x2 cho AND-OR và Belief-State Search."""
  return FarmMap(
      DEFAULT_GRID_8X8,
      DEFAULT_PLANTS,
      DEFAULT_ROBOTS,
      complex_zone=(0, ('D', 'D', 'C', 'D')),
  )


def preset_adversarial():
  """Preset 5 (Nhóm 6): Đua cân bằng — R1=(6,0) và MIN=(7,7) cùng cách đích C2=(2,4) đúng 8 bước."""
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, DEFAULT_ROBOTS, enemy=(7, 7))


PRESETS = {
    'pathfinding': preset_pathfinding,
    'local_search': preset_local_search,
    'csp': preset_csp,
    'complex': preset_complex,
    'adversarial': preset_adversarial,
}
