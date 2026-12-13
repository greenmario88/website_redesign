"""Runs the node:test suites (pricing engine against config.BUILDER, builder.js pure helpers)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from site_build import config

CJS = sorted((Path(__file__).resolve().parent / "js").glob("*.test.cjs"))


def test_pricing_engine_node_suite(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not installed")
    data = tmp_path / "builder.json"
    data.write_text(json.dumps(config.BUILDER), encoding="utf-8")
    r = subprocess.run([node, "--test", *map(str, CJS)], env={**os.environ, "BUILDER_DATA_JSON": str(data)},
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + "\n" + r.stderr
