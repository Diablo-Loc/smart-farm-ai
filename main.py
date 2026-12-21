"""Main entry point for the Smart Farm AI (T11) desktop simulator."""


def main():
  try:
    from ui.app import run_app
  except ImportError:
    print('PySide6 UI (ui/app.py) is not yet merged into this branch.')
    print('Run contract tests with: python tests/test_contract.py')
    return
  run_app()


if __name__ == '__main__':
  main()
