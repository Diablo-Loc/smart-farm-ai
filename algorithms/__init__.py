"""Two-level algorithm registry shared by the UI and contract tests.

To avoid Git merge conflicts:
- Each member only adds their own file inside the matching group folder.
- The team lead imports and registers merged functions in REGISTRY below.
"""

REGISTRY = {
    'uninformed': {
        # e.g. 'BFS': BFS, 'DFS': DFS, 'UCS': UCS, 'DLS': DLS, 'IDS': IDS
    },
    'informed': {
        # e.g. 'GBFS': GBFS, 'A*': A_STAR, 'RBFS': RBFS
    },
    'local': {
        # e.g. 'HC': HILL_CLIMBING, 'SA': SIMULATED_ANNEALING, 'LBS': LOCAL_BEAM_SEARCH
    },
    'csp': {
        # e.g. 'Backtracking': BACKTRACKING_SEARCH
    },
    'complex_env': {
        # e.g. 'AND-OR': AND_OR_SEARCH (Belief mode reuses algorithms from 'uninformed')
    },
    'adversarial': {
        # e.g. 'Minimax': MINIMAX_SEARCH, 'Alpha-Beta': ALPHA_BETA_SEARCH
    },
}
