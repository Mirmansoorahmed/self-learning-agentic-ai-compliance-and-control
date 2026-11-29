"""Tests for slaicc.config and slaicc.signing (task 0.3)."""

from slaicc.config import load_config
from slaicc.models import ChangeRequest
from slaicc.signing import is_fake_key, sign, sign_obj, verify, verify_obj


def test_sign_then_verify():
    sig = sign("hello", "FAKE-DEMO-HMAC-KEY-do-not-use")
    assert verify("hello", sig, "FAKE-DEMO-HMAC-KEY-do-not-use")


def test_tampered_payload_fails_verify():
    sig = sign("hello", "FAKE-DEMO-HMAC-KEY-do-not-use")
    assert not verify("hello!", sig, "FAKE-DEMO-HMAC-KEY-do-not-use")


def test_wrong_key_fails_verify():
    sig = sign("hello", "FAKE-DEMO-HMAC-KEY-do-not-use")
    assert not verify("hello", sig, "FAKE-OTHER-KEY")


def test_sign_obj_round_trip():
    cr = ChangeRequest(cr_id="c", kind="mcp", name="n", version="1", digest="d")
    sig = sign_obj(cr, "FAKE-DEMO-HMAC-KEY-do-not-use")
    assert verify_obj(cr, sig, "FAKE-DEMO-HMAC-KEY-do-not-use")


def test_default_keys_are_fake():
    cfg = load_config()
    assert is_fake_key(cfg.hmac_key)
    assert is_fake_key(cfg.publisher_key)
    assert cfg.is_fake_key(cfg.hmac_key)


def test_config_seed_is_deterministic_default():
    cfg = load_config()
    assert isinstance(cfg.seed, int)
    # Paths resolve under the repo root.
    assert cfg.catalog_dir.name == "catalog"
    assert cfg.publish_dir.name == "publish"
