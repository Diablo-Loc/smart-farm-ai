"""Bảng đăng ký thuật toán 2 tầng (REGISTRY) dùng chung cho UI và bộ kiểm thử.

Quy tắc tránh conflict Git:
- Mỗi thành viên chỉ tạo file thuật toán riêng trong thư mục nhóm tương ứng.
- Khi merge PR vào main, nhóm trưởng mới thêm 1 dòng đăng ký vào REGISTRY bên dưới.
"""

from algorithms.adversarial.expectimax import EXPECTIMAX_SEARCH
from algorithms.complex_env.and_or import AND_OR_SEARCH
from algorithms.csp.ac3 import AC3_SEARCH
from algorithms.csp.backtracking import BACKTRACKING_SEARCH
from algorithms.informed.a_star import A_STAR
from algorithms.informed.gbfs import GBFS
from algorithms.informed.rbfs import RBFS
from algorithms.local.hill_climbing import HILL_CLIMBING
from algorithms.local.local_beam_search import LOCAL_BEAM_SEARCH
from algorithms.local.simulated_annealing import SIMULATED_ANNEALING
from algorithms.uninformed.bfs import BFS
from algorithms.uninformed.ids import IDS
from algorithms.uninformed.ucs import UCS

REGISTRY = {
    'uninformed': {
        'BFS': BFS,
        'UCS': UCS,
        'IDS': IDS,
    },
    'informed': {
        'GBFS': GBFS,
        'A*': A_STAR,
        'RBFS': RBFS,
    },
    'local': {
        'HC': HILL_CLIMBING,
        'SA': SIMULATED_ANNEALING,
        'LBS': LOCAL_BEAM_SEARCH,
    },
    'csp': {
        'Backtracking': BACKTRACKING_SEARCH,
        'AC-3': AC3_SEARCH,
    },
    'complex_env': {
        'AND-OR': AND_OR_SEARCH,
    },
    'adversarial': {
        'Expectimax': EXPECTIMAX_SEARCH,
    },
}
