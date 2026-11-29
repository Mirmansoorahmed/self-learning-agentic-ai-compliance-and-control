"""Golden check: the demo output matches demo/expected_output.md (Req 10, 11)."""

from pathlib import Path

from slaicc.config import Config, load_config
from slaicc.demo import run_demo

CFG = load_config()
EXPECTED = (CFG.repo_root / "demo" / "expected_output.md").read_text().strip()


def test_demo_output_matches_golden(tmp_path):
    cfg = Config(**{
        **CFG.__dict__,
        "ledger_path": tmp_path / "demo.ledger.db",
        "publish_dir": tmp_path / "publish",
    })
    out = run_demo(cfg=cfg)
    produced = "\n".join(out.lines).strip()
    assert produced == EXPECTED, (
        "demo output drifted from demo/expected_output.md:\n"
        f"--- produced ---\n{produced}\n--- expected ---\n{EXPECTED}"
    )


def test_expected_file_exists():
    assert Path(CFG.repo_root / "demo" / "expected_output.md").exists()
