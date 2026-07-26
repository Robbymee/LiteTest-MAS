from __future__ import annotations

from sandbox.policy import SandboxPolicy
from sandbox.restricted_subprocess import RestrictedSubprocessSandbox


class LinuxIsolatedSandbox(RestrictedSubprocessSandbox):
    """Linux isolation adapter.

    Namespace/bubblewrap integration is intentionally not claimed in stage 1.
    On platforms without those capabilities this remains resource-policy
    compatible with RestrictedSubprocessSandbox and reports its capability.
    """

    def __init__(self, policy: SandboxPolicy | None = None) -> None:
        super().__init__(policy or SandboxPolicy(capability_level="resource_limited"))
