"""HERMES_* <-> MUNINN_* 环境变量与家目录向后兼容归一化层。

在任何配置读取之前调用 normalize_env(),使散落各处对旧名/新名的直读都成立。
"""
from __future__ import annotations

import os
import pathlib
import warnings

_OLD = "HERMES_"
_NEW = "MUNINN_"
_warned: set[str] = set()


def _warn_once(key: str) -> None:
    if key not in _warned:
        _warned.add(key)
        warnings.warn(
            f"环境变量 {key} 已弃用,请改用 {key.replace(_OLD, _NEW, 1)};本版本仍兼容。",
            DeprecationWarning,
            stacklevel=2,
        )


def normalize_env(env: dict[str, str] | None = None, *, warn: bool = True) -> None:
    target = os.environ if env is None else env
    for key in list(target.keys()):
        if key.startswith(_OLD):
            new_key = _NEW + key[len(_OLD):]
            if new_key in target:
                # 新名优先:旧名归一到新值
                target[key] = target[new_key]
            else:
                if warn:
                    _warn_once(key)
                target[new_key] = target[key]
        elif key.startswith(_NEW):
            old_key = _OLD + key[len(_NEW):]
            target.setdefault(old_key, target[key])  # 回填旧名,兼容未改的读取点


def resolve_home() -> pathlib.Path:
    v = os.environ.get("MUNINN_HOME")
    if v:
        return pathlib.Path(v)
    v = os.environ.get("HERMES_HOME")
    if v:
        _warn_once("HERMES_HOME")
        return pathlib.Path(v)
    muninn_home = pathlib.Path.home() / ".muninn"
    if muninn_home.exists():
        return muninn_home
    hermes_home = pathlib.Path.home() / ".hermes"
    if hermes_home.exists():
        _warn_once("~/.hermes")
        return hermes_home
    return muninn_home
