import json


def test_codec_manifest_blocks_freeze_when_codec_not_frozen():
    manifest = json.loads(open("protocol/codec/codec_manifest.json", encoding="utf-8").read())
    assert manifest["preferred_codec"] == "canonical_cbor"
    assert manifest["codec_frozen"] is False
    assert manifest["json_payload_allowed_for_freeze"] is False
