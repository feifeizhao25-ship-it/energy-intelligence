"""README 列出的接口必须已经挂上。没挂上的路径不能写进清单。"""
import re
from pathlib import Path

from app.main import app

README = Path(__file__).resolve().parents[1] / "README.md"
ENTRY = re.compile(r"`((?:GET|POST|PUT|DELETE)(?:/(?:GET|POST|PUT|DELETE))*) ([^`]+)`")


def listed_endpoints() -> list[tuple[str, str]]:
    section = README.read_text(encoding="utf-8").split("## API 端点", 1)[1].split("\n## ", 1)[0]
    found = []
    for methods, path in ENTRY.findall(section):
        for method in methods.split("/"):
            found.append((method, path.strip()))
    return found


def test_readme_lists_only_mounted_routes():
    mounted = set()
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if method in {"get", "post", "put", "delete"}:
                mounted.add((method.upper(), path))
    missing = [item for item in listed_endpoints() if item not in mounted]
    assert missing == []
    assert ("GET", "/health") in listed_endpoints()
    assert ("POST", "/api/v1/auth/magic-verify") not in listed_endpoints()
    assert ("GET", "/api/v1/ready") not in listed_endpoints()
