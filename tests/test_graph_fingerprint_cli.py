"""Exercise the public command-line JSON interface, not only the Python helper."""
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "src" / "graph_fingerprint.py"


def test_cli_emits_machine_readable_fingerprint_json(tmp_path: Path):
    ontology = tmp_path / "sample.ttl"
    ontology.write_text(
        '<urn:subject> <urn:predicate> "value" .\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(CLI), str(ontology)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert set(payload) == {"algorithm", "triple_count", "digest"}
    assert payload["algorithm"] == "rdflib-isomorphic-sha256"
    assert payload["triple_count"] == 1
    assert isinstance(payload["digest"], str)
    assert payload["digest"].isdecimal()
