from sandbox.restricted_subprocess import RestrictedSubprocessSandbox


def test_sandbox_blocks_static_dangerous_operations_and_limits_timeout():
    sandbox = RestrictedSubprocessSandbox()
    assert sandbox.run_python("import socket\n").status == "blocked"
    assert sandbox.run_python("eval('1+1')\n").status == "blocked"
    timeout = sandbox.run_python("while True:\n    pass\n")
    assert timeout.status == "limited"
