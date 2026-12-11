from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from visionfx.app import main, parse_args  # noqa: E402


if __name__ == "__main__":
    args = parse_args()
    main(camera_index=args.camera)
