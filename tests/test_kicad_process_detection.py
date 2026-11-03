"""KiCad GUI detection must look at the executable, not paths in the command line."""

import platform
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from utils.kicad_process import KiCADProcessManager, _is_kicad_gui  # noqa: E402

pytestmark = pytest.mark.skipif(platform.system() == "Windows", reason="POSIX ps parsing")


@pytest.mark.parametrize(
    "executable, expected",
    [
        ("kicad", True),
        ("pcbnew", True),
        ("eeschema", True),
        ("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad", True),
        ("python", False),
        ("node", False),
        ("kicad-cli", False),
        ("/home/u/kicad-workspace/.venv/bin/python", False),
    ],
)
def test_executable_names(executable, expected):
    assert _is_kicad_gui(executable) is expected


def test_process_under_kicad_named_folder_is_not_kicad(tmp_path):
    # Reproduces the false positive: a non-KiCad process whose command line
    # contains "/kicad" (an MCP server inside a kicad-workspace checkout).
    folder = tmp_path / "kicad-workspace" / "pcbnew"
    folder.mkdir(parents=True)
    script = folder / "kicad_manager.py"
    script.write_text("import time\ntime.sleep(30)\n")
    process = subprocess.Popen([sys.executable, str(script)])
    try:
        time.sleep(0.3)
        pids = {item["pid"] for item in KiCADProcessManager.get_process_info()}
        assert str(process.pid) not in pids
    finally:
        process.kill()
        process.wait()


def test_running_and_process_list_agree():
    assert KiCADProcessManager.is_running() is bool(KiCADProcessManager.get_process_info())


@pytest.mark.parametrize("name", ["kicad", "pcbnew", "eeschema"])
def test_process_with_kicad_executable_is_detected(tmp_path, name):
    executable = tmp_path / name
    executable.write_bytes(Path("/bin/sleep").read_bytes())
    executable.chmod(0o755)
    process = subprocess.Popen([str(executable), "30"])
    try:
        time.sleep(0.3)
        found = {item["pid"]: item for item in KiCADProcessManager.get_process_info()}
        assert found[str(process.pid)]["name"] == name
        assert KiCADProcessManager.is_running() is True
    finally:
        process.kill()
        process.wait()
