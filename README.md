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

| Algorithm Group | Member 1 (Lead) | Member 2 | Member 3 |
| :--- | :---: | :---: | :---: |
| **1. Uninformed Search** | TBD | TBD | TBD |
| **2. Informed Search** | TBD | TBD | TBD |
| **3. Local Search** | TBD | TBD | TBD |
| **4. Constraint Satisfaction (CSP)** | TBD | TBD | TBD |
| **5. Complex Environment Search** | TBD | TBD | TBD |
| **6. Adversarial Search** | TBD | TBD | TBD |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the Git workflow, I/O contract, and starter templates.
