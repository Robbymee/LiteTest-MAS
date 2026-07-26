import pytest

from state.vector_v2 import StateVectorError, StateVectorV2


def test_bad_statevector_triggers_rejection_fixture():
    good = StateVectorV2(phase="planning", source_role="planner", target_role="executor", state_reference="m11").encode()
    bad = good[:-1] + bytes([good[-1] ^ 0xFF])
    with pytest.raises(StateVectorError):
        StateVectorV2.decode(bad[:-2])


def test_statevector_still_33_bytes():
    assert len(StateVectorV2().encode()) == 33
