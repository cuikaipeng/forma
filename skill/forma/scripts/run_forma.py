#!/usr/bin/env python3
"""Zero-install launcher for the forma skill.

Locates the `forma` repository relative to this script (following symlinks)
or via $FORMA_HOME / installed package, then delegates to `forma.cli.main`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _bootstrap_path() -> None:
    env_home = os.environ.get("FORMA_HOME")
    candidates = []
    if env_home:
        candidates.append(Path(env_home).expanduser().resolve())
    # skill/forma/scripts/run_forma.py -> repo root is 3 parents up
    candidates.append(Path(__file__).resolve().parents[3])

    for root in candidates:
        if (root / "forma" / "__init__.py").is_file():
            root_str = str(root)
            if root_str not in sys.path:
                sys.path.insert(0, root_str)
            return


def main() -> int:
    _bootstrap_path()
    from forma.cli import main as cli_main

    return cli_main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
