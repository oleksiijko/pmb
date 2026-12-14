"""`pmb workspace pull` must not replace the memory of a running daemon."""
from __future__ import annotations

import pytest
from typer.testing import CliRunner

from pmb.cli.commands import daemon, workspace
from pmb.core.git_sync import GitResult, WorkspaceGitSync
from pmb.mcp import registry


@pytest.fixture
def pulls(tmp_pmb_home, monkeypatch):
    monkeypatch.setenv("PMB_WORKSPACE", "mine")
    calls = []

    def fake_pull(self, **kwargs):
        calls.append(kwargs)
        return GitResult(True, "pull", "pulled")

    monkeypatch.setattr(WorkspaceGitSync, "pull", fake_pull)
    return calls


def _run_daemon(monkeypatch, health):
    # this test process stands in for the live daemon
    registry.register_server("streamable-http", host="127.0.0.1", port=1, kind="daemon")
    monkeypatch.setattr(daemon, "_probe", lambda *a, **k: health)


def _pull():
    return CliRunner().invoke(workspace.workspace_app, ["pull"])


def test_pull_runs_without_daemon(pulls):
    assert _pull().exit_code == 0
    assert len(pulls) == 1


@pytest.mark.parametrize("health", [{"workspace": "mine"}, None])
def test_pull_refuses_while_daemon_serves_workspace(pulls, monkeypatch, health):
    _run_daemon(monkeypatch, health)
    res = _pull()
    assert res.exit_code == 1
    assert "daemon is running" in res.output
    assert pulls == []


def test_pull_allows_daemon_of_another_workspace(pulls, monkeypatch):
    _run_daemon(monkeypatch, {"workspace": "other"})
    assert _pull().exit_code == 0
    assert len(pulls) == 1
