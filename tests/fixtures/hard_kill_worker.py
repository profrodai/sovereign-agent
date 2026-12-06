"""A real worker process, for the hard-kill recovery proof.

Run as `python hard_kill_worker.py <root> <assignment_id>`. Opens its own
`Organization` (its own SQLite connection, its own process identity -- a
real, separate process), starts a long-running Scripted provider, and calls
`run_assignment`. The test SIGKILLs this worker while it is blocked inside
`subprocess.run`. The provider watches its captured stdout pipe and exits
when the dead worker closes the pipe.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from sovereign_agent.organization import Organization  # noqa: E402
from sovereign_agent.providers.base import InvocationSpec  # noqa: E402
from sovereign_agent.providers.scripted import ScriptedProvider  # noqa: E402


PROVIDER_WAIT = """\
import os
import time

deadline = time.monotonic() + 120
while time.monotonic() < deadline:
    try:
        os.write(1, b".")
    except BrokenPipeError:
        break
    time.sleep(0.05)
"""


def main() -> None:
    root = Path(sys.argv[1])
    assignment_id = sys.argv[2]

    def build(self: ScriptedProvider, request: object) -> InvocationSpec:  # noqa: ANN001
        return InvocationSpec(
            argv=[sys.executable, "-c", PROVIDER_WAIT],
            cwd=Path(root),
        )

    with patch.object(ScriptedProvider, "build_invocation", build):
        org = Organization(root)
        org.run_assignment(assignment_id)


if __name__ == "__main__":
    main()
