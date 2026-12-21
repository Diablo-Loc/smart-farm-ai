"""Five benchmark farm presets covering all 6 AI algorithm groups (T11)."""

from core.problems import FarmMap

# Standard 8x8 farm layout:
# - Short corridor along col 3 has 3 mud tiles '~' (8 steps, cost=11 from R1=(6,0) to C2=(2,4))
# - Clean detour along row 1 has 0 mud tiles (10 steps, cost=10) -> highlights BFS != UCS & A* < UCS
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
        'has_pest': True,
        'need_check': False,
        'water': 2,
        'fert': 1,
        'care_time': 3,
        'priority': 3,
    },
    {
        'id': 'C3',
        'pos': (6, 7),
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
        'need_check': True,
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
        # Healthy plant (no care needed) -> automatically skipped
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
  """Preset 1 (Groups 1 & 2): Clearly separates BFS (8 steps, cost 11) from UCS/A* (10 steps, cost 10)."""
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, DEFAULT_ROBOTS, enemy=(7, 7))


def preset_local_search():
  """Preset 2 (Group 3): Five pending crops scattered across all 3 farm zones."""
  plants = [dict(p) for p in DEFAULT_PLANTS]
  plants[4]['water'] = 1
  plants[4]['fert'] = 1
  plants[4]['care_time'] = 2
  return FarmMap(DEFAULT_GRID_8X8, plants, DEFAULT_ROBOTS, enemy=(7, 7))


def preset_csp(overload=False):
  """Preset 3 (Group 4): 3-robot allocation by crop type, water, fertilizer, battery, and time."""
  robots = [dict(r) for r in DEFAULT_ROBOTS]
  if overload:
    for r in robots:
      r['max_water'] = 1
      r['battery'] = 6
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, robots, enemy=(7, 7))


def preset_complex():
  """Preset 4 (Group 5): 2x2 greenhouse sub-zone for AND-OR and Belief-State Search."""
  return FarmMap(
      DEFAULT_GRID_8X8,
      DEFAULT_PLANTS,
      DEFAULT_ROBOTS,
      complex_zone=(0, ('D', 'D', 'C', 'D')),
  )


def preset_adversarial():
  """Preset 5 (Group 6): Balanced race — MAX R1=(6,0) vs MIN=(7,7) toward C2=(2,4) (both 8 steps away)."""
  return FarmMap(DEFAULT_GRID_8X8, DEFAULT_PLANTS, DEFAULT_ROBOTS, enemy=(7, 7))


PRESETS = {
    'pathfinding': preset_pathfinding,
    'local_search': preset_local_search,
    'csp': preset_csp,
    'complex': preset_complex,
    'adversarial': preset_adversarial,
}
