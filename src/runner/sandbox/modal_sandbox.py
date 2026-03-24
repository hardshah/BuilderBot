from __future__ import annotations

import os
import pathlib
import shutil
import subprocess

from runner.errors import SandboxCommandRejected


ALLOWED_COMMAND_PREFIXES = (
    "dotnet build",
    "dotnet test",
    "dotnet format",
    "dotnet list package",
    "dotnet add package",
    "dotnet remove package",
    "git clone",
    "git checkout",
    "git add",
    "git commit",
    "git push",
)


class ModalSandbox:
    def __init__(self, repo_root: str | None = None, github_token: str | None = None) -> None:
        self._repo_root = repo_root or os.getcwd()
        self._github_token = github_token or os.getenv("GITHUB_TOKEN", "")
        self._allowed_write_paths: set[str] = set()
        self._in_retry: bool = False

    def setup(self, repo_url: str) -> None:
        parts = repo_url.rstrip("/").replace(".git", "").split("/")
        if len(parts) < 2:
            raise SandboxCommandRejected(f"Rejected repo url '{repo_url}': invalid format")
        owner, repo = parts[-2], parts[-1]
        auth_url = f"https://x-access-token:{self._github_token}@github.com/{owner}/{repo}.git"
        workspace_root = pathlib.Path(self._repo_root).resolve()
        target = workspace_root / repo
        if target.exists():
            shutil.rmtree(target)
        proc = subprocess.run(
            f"git clone {auth_url} {repo}",
            cwd=str(workspace_root),
            shell=True,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise SandboxCommandRejected(
                f"git clone failed for '{repo_url}': {proc.stderr.strip()}"
            )
        self._repo_root = str(target.resolve())
        self._allowed_write_paths = set()
        for rel in self.list_files("."):
            resolved = (pathlib.Path(self._repo_root) / rel).resolve()
            if resolved.is_file():
                self._allowed_write_paths.add(str(resolved))

    def _validate_path(self, path: str) -> pathlib.Path:
        if os.path.isabs(path):
            raise SandboxCommandRejected(f"Rejected path '{path}': absolute paths are not allowed")
        if ".." in pathlib.PurePosixPath(path).parts:
            raise SandboxCommandRejected(f"Rejected path '{path}': path traversal segment '..' is not allowed")
        resolved = (pathlib.Path(self._repo_root) / path).resolve()
        root = pathlib.Path(self._repo_root).resolve()
        try:
            resolved.relative_to(root)
        except ValueError as exc:
            raise SandboxCommandRejected(f"Rejected path '{path}': resolves outside repo root") from exc
        return resolved

    def run_command(self, cmd: str, timeout_sec: int = 300) -> tuple[str, str, int]:
        if not any(cmd.startswith(p) for p in ALLOWED_COMMAND_PREFIXES):
            raise SandboxCommandRejected(f"Rejected command: {cmd}")
        proc = subprocess.run(
            cmd,
            cwd=self._repo_root,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        return proc.stdout, proc.stderr, proc.returncode

    def read_file(self, path: str) -> str:
        return self._validate_path(path).read_text(encoding="utf-8")

    def write_file(self, path: str, content: str) -> None:
        target = self._validate_path(path)
        if self._in_retry and str(target) not in self._allowed_write_paths:
            raise SandboxCommandRejected(
                f"Write rejected: {path} is a new file not present "
                f"after initial clone. Agent may not create new files "
                f"during retry."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def list_files(self, directory: str) -> list[str]:
        target = self._validate_path(directory)
        if target.is_file():
            return [str(pathlib.Path(directory))]
        base = pathlib.Path(self._repo_root)
        return sorted(str(p.relative_to(base)) for p in target.rglob("*"))

    def teardown(self) -> None:
        return None
