"""Check the archived research tree against the migration manifest."""
import argparse
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent / "historical"
SNAPSHOT = "0ddbd2714"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=BASE / SNAPSHOT,
                        help="archive root or full historical SolidGrad checkout")
    root = parser.parse_args().root.resolve()
    lines = (BASE / f"{SNAPSHOT}.sha256").read_text(encoding="utf-8").splitlines()
    failed = []
    for line in lines:
        digest, name = line.split("  ", 1)
        path = root / name
        if (not path.resolve().is_relative_to(root) or not path.is_file()
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
            failed.append(name)
    if failed:
        raise SystemExit(f"{len(failed)} missing or changed files\n" + "\n".join(failed))
    print(f"Verified {len(lines)} archived files in {root}")


if __name__ == "__main__":
    main()
