"""Bảng đăng ký thuật toán 2 tầng (REGISTRY) dùng chung cho UI và bộ kiểm thử.

Quy tắc tránh conflict Git:
- Mỗi thành viên chỉ tạo file thuật toán riêng trong thư mục nhóm tương ứng.
- Khi merge PR vào main, nhóm trưởng mới thêm 1 dòng đăng ký vào REGISTRY bên dưới.
"""

from algorithms.informed.gbfs import GBFS
from algorithms.informed.rbfs import RBFS
from algorithms.local.hill_climbing import HILL_CLIMBING
from algorithms.local.local_beam_search import LOCAL_BEAM_SEARCH
from algorithms.uninformed.bfs import BFS
from algorithms.uninformed.ids import IDS

REGISTRY = {
    'uninformed': {
        'BFS': BFS,
        'IDS': IDS,
    },
    'informed': {
        'GBFS': GBFS,
        'RBFS': RBFS,
    },
    'local': {
        'HC': HILL_CLIMBING,
        'LBS': LOCAL_BEAM_SEARCH,
    },
    'csp': {
        # VD: 'Backtracking': BACKTRACKING_SEARCH
    },
    'complex_env': {
        # VD: 'AND-OR': AND_OR_SEARCH (chế độ Belief dùng lại các hàm ở nhóm 'uninformed')
    },
    'adversarial': {
        # VD: 'Minimax': MINIMAX_SEARCH, 'Alpha-Beta': ALPHA_BETA_SEARCH
    },
}
