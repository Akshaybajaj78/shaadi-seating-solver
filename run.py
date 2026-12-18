"""Launch Shaadi Studio from the project root, regardless of working directory."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'backend'))
from seating.api import main
if __name__ == '__main__':
    main()
