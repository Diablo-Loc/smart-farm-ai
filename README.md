# Smart Farm AI — Smart Agriculture Robot for Crop Care and Management (T11)

Final project for **Artificial Intelligence** — simulating a multi-robot crop care and farm management system across all **6 classical AI search groups** from *Russell & Norvig (AIMA)*.

## 1. Project Structure

```text
smart-farm-ai/
├── core/          # Shared FarmMap, Node, 6 AI problem formulations, and 5 presets
├── algorithms/    # 6 search algorithm groups (1 file per algorithm) + REGISTRY
├── ui/            # PySide6 + Qt Designer desktop simulator and Benchmark dialog
├── assets/        # 2D top-down PNG sprites for the farm map
├── tests/         # Standalone console contract tests (no GUI required)
├── main.py        # Application entry point
└── CONTRIBUTING.md
```

## 2. Quick Start

```bash
# 1. (Optional) Create & activate a clean virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# 2. Run core & algorithm contract tests (Python 3.10+, no external packages required)
python tests/test_contract.py

# 3. Install GUI dependency and launch the desktop simulator
pip install -r requirements.txt
python main.py
```

## 3. Team Task Allocation (3 Members)

| Algorithm Group | Loc (Lead) | Minh | Quy |
| :--- | :---: | :---: | :---: |
| **1. Uninformed Search** | `IDS` | `BFS` | `UCS` |
| **2. Informed Search** | `RBFS` | `GBFS` | `A*` |
| **3. Local Search** | `Hill Climbing` | `Local Beam Search` | `Simulated Annealing` |
| **4. Constraint Satisfaction (CSP)** | TBD | TBD | TBD |
| **5. Complex Environment Search** | `AND-OR Search` *(Nondeterministic)* | `Belief Search (BFS)` *(Sensorless 64)*\* | `Belief Search (UCS)` *(Partial Obs. 8)*\* |
| **6. Adversarial Search** | TBD | TBD | TBD |

*\*Belief-State Search (Sensorless 64 states & Partially Observable 8 states) reuses Group 1 `BFS` / `UCS` directly on `BeliefCareProblem`.*
*Note: Groups 4 (CSP) and 6 (Adversarial) will be assigned once covered in class. Loc (Lead) also maintains `core/`, `ui/`, and PR integration.*

See [CONTRIBUTING.md](CONTRIBUTING.md) for the Git workflow, I/O contract, and starter templates.
