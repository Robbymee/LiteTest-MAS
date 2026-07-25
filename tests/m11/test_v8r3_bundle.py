from scripts.build_m11_v8r3_openeuler_bundle import LOCK, REQUIRED_WHEELS, STAGE, runner_script


def test_v8r3_bundle_lock_and_runner_are_offline_and_remote_provider_explicit() -> None:
    assert STAGE == "m11_openeuler_v8r3r3_bundle_20260725"
    assert LOCK == ("cbor2==5.6.5", "pytest==9.0.3")
    assert len(REQUIRED_WHEELS) == 7
    text = runner_script()
    assert "--no-index" in text and "M11_V8R2_LLM_BASE_URL is required" in text
    assert "--platform-label openeuler" in text
