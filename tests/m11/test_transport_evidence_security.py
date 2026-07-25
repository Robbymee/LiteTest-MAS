from __future__ import annotations

import json

from protocol.transport.transport_evidence_security import scan_evidence


def test_security_scan_allows_openEuler_kernel_release_but_rejects_ipv4(tmp_path):
    platform_identity = tmp_path / "platform_identity.json"
    platform_identity.write_text(json.dumps({"release": "6.6.0-132.0.0.111.oe2403sp3.x86_64"}), encoding="utf-8")
    assert scan_evidence([platform_identity])["valid"]

    network = tmp_path / "network.json"
    network.write_text(json.dumps({"value": "192.168.77.2"}), encoding="utf-8")
    audit = scan_evidence([network])
    assert not audit["valid"]
    assert audit["issues"] == [{"file": "network.json", "kind": "sensitive_value"}]
