from pathlib import Path

import pytest

from runner.errors import SandboxCommandRejected
from runner.sandbox.modal_sandbox import ModalSandbox


def test_absolute_path_rejected_by_read_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    with pytest.raises(SandboxCommandRejected):
        sb.read_file("/etc/passwd")


def test_traversal_rejected_by_read_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    with pytest.raises(SandboxCommandRejected):
        sb.read_file("../../etc/passwd")


def test_valid_relative_path_accepted_by_read_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    p = tmp_path / "a.txt"
    p.write_text("ok", encoding="utf-8")
    assert sb.read_file("a.txt") == "ok"


def test_absolute_path_rejected_by_write_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    with pytest.raises(SandboxCommandRejected):
        sb.write_file("/tmp/x", "x")


def test_traversal_rejected_by_write_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    with pytest.raises(SandboxCommandRejected):
        sb.write_file("../../x", "x")


def test_valid_relative_path_accepted_by_write_file(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    sb.write_file("dir/f.txt", "ok")
    assert (tmp_path / "dir" / "f.txt").read_text(encoding="utf-8") == "ok"


def test_absolute_path_rejected_by_list_files(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    with pytest.raises(SandboxCommandRejected):
        sb.list_files("/tmp")


def test_retry_allows_write_to_existing_path(tmp_path: Path):
    existing = tmp_path / "existing.txt"
    existing.write_text("old", encoding="utf-8")
    sb = ModalSandbox(repo_root=str(tmp_path))
    sb._allowed_write_paths = {str(existing.resolve())}
    sb._in_retry = True
    sb.write_file("existing.txt", "new")
    assert existing.read_text(encoding="utf-8") == "new"


def test_retry_rejects_write_to_new_path(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    sb._allowed_write_paths = set()
    sb._in_retry = True
    with pytest.raises(SandboxCommandRejected):
        sb.write_file("new.txt", "x")


def test_initial_step_allows_write_to_new_path(tmp_path: Path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    sb._allowed_write_paths = set()
    sb._in_retry = False
    sb.write_file("new.txt", "x")
    assert (tmp_path / "new.txt").read_text(encoding="utf-8") == "x"
