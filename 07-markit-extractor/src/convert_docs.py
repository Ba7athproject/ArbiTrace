import os
from pathlib import Path
import fnmatch
import yaml
from markitdown import MarkItDown  # type: ignore


def load_config(path: str = "markit_config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def iter_files(base: Path, patterns: list[str], exclude: list[str]) -> list[Path]:
    for root, _, files in os.walk(base):
        root_path = Path(root)
        for name in files:
            full = root_path / name
            if any(fnmatch.fnmatch(name, p) for p in patterns) and not any(
                fnmatch.fnmatch(name, e) for e in exclude
            ):
                yield full


def convert_all():
    config = load_config()
    input_dir = Path(config["input_dir"]).resolve()
    out_dir = Path(config["output_markdown_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    md = MarkItDown()

    for path in iter_files(
        input_dir,
        config.get("include_patterns", ["*.pdf", "*.docx"]),
        config.get("exclude_patterns", []),
    ):
        rel = path.relative_to(input_dir)
        out_path = out_dir / rel.with_suffix(".md")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        print(f"Converting: {path} -> {out_path}")
        result = md.convert(str(path))
        out_path.write_text(result.markdown, encoding="utf-8")


if __name__ == "__main__":
    convert_all()