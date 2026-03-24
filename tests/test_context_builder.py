from pathlib import Path

from runner.agent.context_builder import build_initial_context
from runner.sandbox.modal_sandbox import ModalSandbox


def test_context_includes_all_small_csproj_set(tmp_path: Path):
    for i in range(3):
        p = tmp_path / f"p{i}" / f"p{i}.csproj"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"<Project>{i}</Project>", encoding="utf-8")
    (tmp_path / "a.sln").write_text("sln", encoding="utf-8")

    sb = ModalSandbox(repo_root=str(tmp_path))
    ctx = build_initial_context(sb)
    assert ctx.count("[CSPROJ]") == 3


def test_context_caps_large_csproj_set(tmp_path: Path):
    for i in range(25):
        p = tmp_path / f"group{i:02d}" / f"p{i}.csproj"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"<Project>{i}</Project>", encoding="utf-8")
    (tmp_path / "a.sln").write_text("sln", encoding="utf-8")

    sb = ModalSandbox(repo_root=str(tmp_path))
    ctx = build_initial_context(sb)
    assert ctx.count("[CSPROJ]") == 20
    assert "[CSPROJ SUMMARY — 5 additional project files not fully loaded]" in ctx
