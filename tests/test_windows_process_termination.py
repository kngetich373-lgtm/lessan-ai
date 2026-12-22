"""Windows-specific process-tree termination regression tests."""

from unittest.mock import Mock

from automation import command_executor


def test_windows_kill_uses_taskkill_for_entire_process_tree(monkeypatch):
    process = Mock()
    process.pid = 4321
    process.poll.return_value = None
    taskkill = Mock()
    monkeypatch.setattr(command_executor.os, "name", "nt")
    monkeypatch.setattr(command_executor.subprocess, "run", taskkill)

    command_executor.CommandExecutor._kill(process)

    args, kwargs = taskkill.call_args
    assert args[0] == ["taskkill", "/PID", "4321", "/T", "/F"]
    assert kwargs["check"] is False
    assert kwargs["timeout"] == 10
    process.kill.assert_called_once_with()


def test_windows_kill_falls_back_to_direct_kill_if_taskkill_fails(monkeypatch):
    process = Mock()
    process.pid = 9876
    process.poll.return_value = None
    monkeypatch.setattr(command_executor.os, "name", "nt")

    def fail_taskkill(*args, **kwargs):
        raise OSError("taskkill unavailable")

    monkeypatch.setattr(command_executor.subprocess, "run", fail_taskkill)
    command_executor.CommandExecutor._kill(process)

    process.kill.assert_called_once_with()
