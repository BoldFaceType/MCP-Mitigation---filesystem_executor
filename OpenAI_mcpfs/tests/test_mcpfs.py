import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcpfs.cli import main  # noqa: E402

FAKE = str(Path(__file__).with_name("fake_server.py"))


@pytest.fixture
def config(tmp_path):
    path = tmp_path / "mcpfs.json"
    path.write_text(json.dumps({"servers": {"fake": {
        "command": [sys.executable, FAKE], "allow_tools": ["echo", "../evil/tool"],
    }}}))
    return path


def test_sync_renders_docs_and_scripts_without_escaping(config, tmp_path):
    out = tmp_path / "mnt"
    assert main(["sync", "--config", str(config), "--out", str(out)]) == 0
    root = out / "fake"
    assert (root / "echo.md").read_text().startswith("# fake/echo")
    assert (root / "echo").stat().st_mode & 0o111
    assert not (root / "secret").exists()  # filtered by allow_tools
    assert not (tmp_path / "evil").exists()
    assert all(p.resolve().is_relative_to(root.resolve()) for p in root.rglob("*"))


def test_generated_script_calls_tool(config, tmp_path):
    out = tmp_path / "mnt"
    main(["sync", "--config", str(config), "--out", str(out)])
    run = subprocess.run([str(out / "fake" / "echo"), '{"text": "hi"}'],
                         capture_output=True, text=True, cwd=tmp_path)
    assert run.stdout.strip() == "echo:hi"


def test_call_blocks_tool_outside_allow_list(config, capsys):
    assert main(["call", "--config", str(config), "fake", "secret"]) == 2
    assert "not allowed" in capsys.readouterr().err
