import json
import subprocess
import sys
from pathlib import Path


def test_golden_set_schema_y_ejecucion(tmp_path):
    golden_path = Path("data/golden_set.jsonl")
    assert golden_path.exists()

    lines = [ln for ln in golden_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 5
    for ln in lines:
        item = json.loads(ln)
        for key in ("id", "pregunta", "ruta_esperada", "bloqueada_esperada", "requiere_hitl"):
            assert key in item

    traces_out = tmp_path / "traces.jsonl"
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/evaluar_golden_set.py",
            "--golden",
            str(golden_path),
            "--traces-out",
            str(traces_out),
            "--db-path",
            str(tmp_path / "empty.db"),
            "--index-dir",
            str(tmp_path / "empty_indices"),
            "--min-pass-rate",
            "0.8",
        ],
        cwd="/content/anmat-qc-qa-agent",
        env={"PYTHONPATH": "src", "PATH": "/usr/local/bin:/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"{proc.stdout}\n{proc.stderr}"
    assert traces_out.exists()
