"""Bảng đăng ký thuật toán 2 tầng (REGISTRY) dùng chung cho UI và bộ kiểm thử.

Quy tắc tránh conflict Git:
- Mỗi thành viên chỉ tạo file thuật toán riêng trong thư mục nhóm tương ứng.
- Khi merge PR vào main, nhóm trưởng mới thêm 1 dòng đăng ký vào REGISTRY bên dưới.
"""

REGISTRY = {
    'uninformed': {
        # VD: 'BFS': BFS, 'DFS': DFS, 'UCS': UCS, 'DLS': DLS, 'IDS': IDS
    },
    'informed': {
        # VD: 'GBFS': GBFS, 'A*': A_STAR, 'RBFS': RBFS
    },
    'local': {
        # VD: 'HC': HILL_CLIMBING, 'SA': SIMULATED_ANNEALING, 'LBS': LOCAL_BEAM_SEARCH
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
