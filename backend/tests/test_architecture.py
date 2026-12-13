import ast
import unittest
from pathlib import Path


class ArchitectureTests(unittest.TestCase):
    def test_core_does_not_import_outer_layers(self) -> None:
        source_root = Path(__file__).resolve().parents[1] / "src"
        outer_modules = {"adapters", "main", "fastapi", "pydantic", "sqlite3", "uvicorn"}
        for layer in ("domain", "application"):
            forbidden = outer_modules | ({"application"} if layer == "domain" else set())
            for path in (source_root / layer).rglob("*.py"):
                with self.subTest(path=path.relative_to(source_root)):
                    tree = ast.parse(path.read_text(encoding="utf-8"))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            imports = [alias.name for alias in node.names]
                        elif isinstance(node, ast.ImportFrom) and node.level == 0:
                            imports = [node.module]
                        else:
                            continue
                        for module in imports:
                            self.assertNotIn(
                                module.split(".", 1)[0], forbidden,
                                f"Line {node.lineno}: {module}",
                            )
