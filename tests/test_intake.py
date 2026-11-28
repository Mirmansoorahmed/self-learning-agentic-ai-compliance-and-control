"""Tests for Phase 3.1: intake dedupe + evidence reuse (Req 4.x)."""

import pytest

from slaicc.crstore import CrStore
from slaicc.intake import Intake


@pytest.fixture
def intake(tmp_path):
    crs = CrStore(tmp_path / "cr.db")
    ink = Intake(crs, tmp_path / "ev.db")
    yield ink, crs
    ink.close()
    crs.close()


def _req():
    return {"kind": "mcp", "name": "doc-ocr", "version": "1.0.0", "digest": "sha256:abc"}


def test_three_sources_collapse_to_one_cr(intake):
    ink, crs = intake
    cr1 = ink.submit(_req(), "ticket")
    cr2 = ink.submit(_req(), "blocked_call")
    cr3 = ink.submit(_req(), "drift")
    assert cr1.cr_id == cr2.cr_id == cr3.cr_id
    assert set(cr3.sources) == {"ticket", "blocked_call", "drift"}
    assert len(crs.all()) == 1


def test_different_version_is_a_new_cr(intake):
    ink, crs = intake
    a = ink.submit(_req(), "ticket")
    b = ink.submit({**_req(), "version": "1.0.1"}, "ticket")
    assert a.cr_id != b.cr_id
    assert len(crs.all()) == 2


def test_evidence_reuse_by_digest(intake):
    ink, _crs = intake
    assert ink.cached_evidence("sha256:abc") is None
    ink.store_evidence("sha256:abc", {"overall": "pass"})
    assert ink.cached_evidence("sha256:abc") == {"overall": "pass"}
