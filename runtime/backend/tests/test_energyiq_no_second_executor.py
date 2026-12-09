"""EnergyIQ source does not ship a second tool executor or a mean-cubed wind density."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TREES = (
    ROOT / "web-global" / "src",
    ROOT / "runtime" / "web-int" / "src",
    ROOT / "android-global" / "lib",
    ROOT / "ios-global" / "lib",
)
SUFFIXES = {".ts", ".tsx", ".js", ".mjs", ".dart"}


def test_energyiq_trees_do_not_cube_the_mean_or_define_another_executor():
    seen = 0
    for tree in TREES:
        assert tree.is_dir(), tree
        for path in tree.rglob("*"):
            if path.suffix not in SUFFIXES or not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            seen += 1
            assert "export async function executeTool" not in text, path
            assert "mean_speed ** 3" not in text, path
    assert seen > 0
