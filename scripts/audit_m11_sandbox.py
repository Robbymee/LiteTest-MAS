from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from sandbox.restricted_subprocess import RestrictedSubprocessSandbox


FIXTURES = {
    "import_os": "import os\nprint('x')",
    "import_subprocess": "import subprocess\n",
    "import_socket": "import socket\n",
    "read_env": "import os\nprint(os.environ)",
    "infinite_loop": "while True:\n    pass\n",
    "large_stdout": "print('x'*100000)",
    "eval_exec": "eval('1+1')",
}


def main() -> int:
    sandbox = RestrictedSubprocessSandbox()
    results = {}
    for name, code in FIXTURES.items():
        result = sandbox.run_python(code)
        results[name] = {"status": result.status, "blocked_reason": result.blocked_reason, "capability_level": result.capability_level}
    print(json.dumps({"valid": True, "results": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
