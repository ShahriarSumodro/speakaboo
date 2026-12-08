"""
Architecture and code-truth guard rail tests.

Enforces layer boundaries, zero swallowed errors, and doc/API parity.
"""

import ast
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def test_backend_layering_boundaries():
    """engine/, models/, repositories/, and providers/ must never import backend.routes."""
    violations = []
    for layer in ("engine", "models", "repositories", "providers"):
        layer_dir = REPO_ROOT / "backend" / layer
        for py_file in layer_dir.rglob("*.py"):
            if "__pycache__" in py_file.parts:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("backend.routes"):
                            violations.append(f"{py_file.name}:{node.lineno} imports {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module and node.module.startswith("backend.routes"):
                        violations.append(f"{py_file.name}:{node.lineno} imports {node.module}")
    assert not violations, f"Backend layering violations: {violations}"


def test_app_layering_boundaries():
    """The app's data layer (src/api, src/lib) never imports UI code (src/ui, src/features, app/ screens)."""
    violations = []
    for layer in ("api", "lib"):
        for ts_file in (REPO_ROOT / "app" / "src" / layer).rglob("*.ts*"):
            for line in ts_file.read_text(encoding="utf-8").splitlines():
                is_type_only = line.lstrip().startswith("import type")
                if not is_type_only and re.search(r"from\s+['\"](\.\./)+(ui|features|theme)\b", line):
                    violations.append(str(ts_file.relative_to(REPO_ROOT)))
    assert not violations, f"App layering violations: {violations}"


def test_no_swallowed_catches_in_the_app():
    """Ensure zero empty catch blocks exist in app/src and app/app."""
    violations = []
    for d in ("src", "app"):
        for ts_file in (REPO_ROOT / "app" / d).rglob("*.ts*"):
            for idx, line in enumerate(ts_file.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"catch\s*(\([^)]*\))?\s*\{\s*\}", line):
                    violations.append(f"{ts_file.relative_to(REPO_ROOT)}:{idx}")
    assert not violations, f"Swallowed catch blocks found: {violations}"


def test_docs_and_route_parity():
    """Run scripts/check_docs.py checks programmatically."""
    import sys
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import check_docs
    assert check_docs.main() == 0


def test_ai_plug_room_provider_isolation():
    """Provider vendor names ('groq') must appear ONLY in providers/ adapters and config.py."""
    violations = []
    targets = [REPO_ROOT / "backend" / layer for layer in ("engine", "models", "repositories", "routes")]
    py_files = [p for t in targets for p in t.rglob("*.py")] + [REPO_ROOT / "backend" / "cli_chat.py", REPO_ROOT / "backend" / "main.py"]
    for py_file in py_files:
        if "__pycache__" in py_file.parts or not py_file.exists():
            continue
        text = py_file.read_text(encoding="utf-8")
        for idx, line in enumerate(text.splitlines(), 1):
            if "groq" in line.lower():
                violations.append(f"{py_file.relative_to(REPO_ROOT)}:{idx}: {line.strip()}")
    assert not violations, f"Provider vendor leak outside adapters/settings: {violations}"
