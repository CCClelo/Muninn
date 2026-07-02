import pathlib
import pytest
import muninn_env_compat as ec


def test_old_name_mirrored_to_new():
    env = {"HERMES_API_KEY": "abc"}
    ec.normalize_env(env, warn=False)
    assert env["MUNINN_API_KEY"] == "abc"
    assert env["HERMES_API_KEY"] == "abc"  # 旧名保留,不破坏旧读取


def test_new_name_wins_on_conflict():
    env = {"HERMES_API_KEY": "old", "MUNINN_API_KEY": "new"}
    ec.normalize_env(env, warn=False)
    assert env["MUNINN_API_KEY"] == "new"
    assert env["HERMES_API_KEY"] == "new"  # 归一到新值,两名一致


def test_new_name_back_filled_to_old():
    # 代码里若已改用 MUNINN_,旧读取点仍能拿到值
    env = {"MUNINN_DEV": "1"}
    ec.normalize_env(env, warn=False)
    assert env["HERMES_DEV"] == "1"


def test_unrelated_keys_untouched():
    env = {"PATH": "/usr/bin"}
    ec.normalize_env(env, warn=False)
    assert env == {"PATH": "/usr/bin"}


def test_resolve_home_prefers_muninn_env(monkeypatch, tmp_path):
    monkeypatch.setenv("MUNINN_HOME", str(tmp_path / "m"))
    monkeypatch.delenv("HERMES_HOME", raising=False)
    assert ec.resolve_home() == tmp_path / "m"


def test_resolve_home_falls_back_to_hermes_home(monkeypatch, tmp_path):
    monkeypatch.delenv("MUNINN_HOME", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "h"))
    ec._warned.clear()  # 确保弃用警告在本用例中确实触发,与执行顺序无关
    with pytest.warns(DeprecationWarning):
        assert ec.resolve_home() == tmp_path / "h"
