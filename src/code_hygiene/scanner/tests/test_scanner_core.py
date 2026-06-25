import ast
import sys
from pathlib import Path

from code_hygiene.scanner import scan_file, scan_source


PYTHON_SAMPLE = """def collect(item, bucket=[]):
    bucket.append(item)
    return bucket

try:
    collect("x")
except Exception:
    print("debug")

# TODO: remove the fallback after migration
"""


def test_scan_source_returns_observation_shape_for_python_and_neutral_rules():
    observations = scan_source(PYTHON_SAMPLE, file="pkg/example.py")
    by_rule = {observation.rule_id: observation for observation in observations}

    assert set(by_rule) == {
        "neutral.todo-comment",
        "python.broad-except",
        "python.debug-print",
        "python.mutable-default",
    }

    broad = by_rule["python.broad-except"]
    assert broad.severity == "medium"
    assert broad.confidence == 0.78
    assert broad.file == "pkg/example.py"
    assert broad.line == 7
    assert broad.message
    assert broad.span_hash is not None
    assert len(broad.span_hash) == 64
    assert broad.to_mapping()["rule_id"] == "python.broad-except"


def test_scan_file_accepts_a_single_changed_file(tmp_path):
    path = tmp_path / "changed.py"
    path.write_text(PYTHON_SAMPLE, encoding="utf-8")

    observations = scan_file(path)

    assert {observation.rule_id for observation in observations} >= {
        "python.broad-except",
        "python.mutable-default",
    }
    assert {observation.file for observation in observations} == {str(path)}


def test_scanner_modules_import_only_stdlib_or_code_hygiene_modules():
    scanner_dir = Path(__file__).resolve().parents[1]
    allowed_roots = set(sys.stdlib_module_names) | {"__future__", "code_hygiene"}
    imported_roots: set[str] = set()

    for path in scanner_dir.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.level == 0:
                    imported_roots.add(node.module.split(".", 1)[0])

    assert imported_roots <= allowed_roots
