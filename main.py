"""Main entry point for the Smart Farm AI (T11) desktop simulator."""


def main():
  try:
    from ui.app import run_app
  except ImportError as exc:
    print(f'Cannot launch PySide6 GUI ({exc}).')
    print('Install dependencies with: pip install -r requirements.txt')
    print('Or run console tests with: python tests/test_contract.py')
    return
  run_app()


if __name__ == '__main__':
  main()
