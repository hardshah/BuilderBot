from __future__ import annotations

from pathlib import Path
from runner.config import load_settings

MAX_TREE_DEPTH = 4
SKIP_DIRS = {"bin", "obj", ".git", "node_modules", ".vs"}
MAX_FILE_CHARS = 50_000
MAX_CSPROJ_FULL_CONTENT = 20


def _tree_lines(root: Path, base: Path, depth: int = 0) -> list[str]:
    if depth > MAX_TREE_DEPTH:
        return []
    lines: list[str] = []
    for p in sorted(root.iterdir(), key=lambda x: x.name):
        if p.name in SKIP_DIRS:
            continue
        rel = p.relative_to(base)
        lines.append(f"- {rel}/" if p.is_dir() else f"- {rel}")
        if p.is_dir():
            lines.extend(_tree_lines(p, base, depth + 1))
    return lines


def build_initial_context(sandbox) -> str:
    settings = load_settings()
    repo_root = Path(sandbox._repo_root)
    sln_files = sorted(repo_root.rglob("*.sln"))
    csproj_files = sorted(
        repo_root.rglob("*.csproj"),
        key=lambda p: (len(p.relative_to(repo_root).parts), str(p.relative_to(repo_root))),
    )
    tree = "\n".join(_tree_lines(repo_root, repo_root))

    chunks = ["[DIRECTORY TREE]", tree]
    for sln in sln_files:
        text = sln.read_text(encoding="utf-8")[:MAX_FILE_CHARS]
        chunks.append(f"[SLN] {sln.relative_to(repo_root)}\n{text}")
    max_full = min(MAX_CSPROJ_FULL_CONTENT, settings.max_csproj_full_content)
    full_files = csproj_files if len(csproj_files) <= max_full else csproj_files[:max_full]
    summary_files = [] if len(csproj_files) <= max_full else csproj_files[max_full:]

    for proj in full_files:
        text = proj.read_text(encoding="utf-8")[:MAX_FILE_CHARS]
        chunks.append(f"[CSPROJ] {proj.relative_to(repo_root)}\n{text}")
    if summary_files:
        chunks.append(
            f"[CSPROJ SUMMARY — {len(summary_files)} additional project files not fully loaded]"
        )
        for proj in summary_files:
            chunks.append(f"- {proj.stem}: {proj.relative_to(repo_root)}")
        chunks.append("- Request any omitted project file with read_file(path).")
    return "\n\n".join(chunks)
