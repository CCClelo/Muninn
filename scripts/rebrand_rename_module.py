"""改名单个顶层模块/包并更新其所有引用。

用法: python scripts/rebrand_rename_module.py OLD NEW
例:   python scripts/rebrand_rename_module.py hermes_time muninn_time

做两件事:
1. 若存在同名顶层文件 OLD.py,则 `git mv OLD.py NEW.py`;若存在同名目录(包),则 `git mv OLD NEW`。
2. 在全仓 .py 文件中,把作为**完整标识符**出现的 OLD 替换为 NEW(词边界 \\bOLD\\b)。

为什么用词边界整标识符替换,而非只改 import / OLD. 属性访问:
- 需要覆盖裸引用(如 mock 的 patch.object 把模块作为参数传入)、
  importlib 动态导入的字符串,以及模块 getLogger(__name__) 改名后与之耦合的 logger 名字符串。
- 词边界(\\b)天然保护前后缀不同的标识符(下划线/字母是 word 字符,不构成边界)。
这不是无差别 sed:目标是一个高度独特的标识符 token,且每次改名后用测试把关。

本脚本把自身排除在替换之外(SELF),以免损坏这段说明中的示例 token。
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import pathlib

SELF = "rebrand_rename_module.py"
EXCLUDE_DIRS = {".git", ".venv", "node_modules", "web_dist", "tui_dist", "__pycache__"}
EXCLUDE_FILES = {"uv.lock", "package-lock.json", SELF}


def py_files():
    for p in pathlib.Path(".").rglob("*.py"):
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.name in EXCLUDE_FILES:
            continue
        yield p


def atomic_write(path: pathlib.Path, text: str) -> None:
    """Write via a temp file + os.replace, retrying once on transient OSError.

    In-place ``write_text`` on very large files intermittently raises
    ``OSError: [Errno 22]`` on Windows; the temp-file + atomic-replace pattern
    avoids it and guarantees a file is never left half-written.
    """
    tmp = path.with_suffix(path.suffix + ".rebrandtmp")
    for attempt in range(2):
        try:
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
            return
        except OSError:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
            if attempt == 1:
                raise
            time.sleep(0.2)


def main(old: str, new: str) -> None:
    old_file = pathlib.Path(f"{old}.py")
    old_pkg = pathlib.Path(old)
    if old_file.exists():
        subprocess.run(["git", "mv", f"{old}.py", f"{new}.py"], check=True)
    elif old_pkg.is_dir():
        subprocess.run(["git", "mv", old, new], check=True)

    pat = re.compile(rf"\b{re.escape(old)}\b")
    changed = 0
    for p in py_files():
        text = p.read_text(encoding="utf-8")
        new_text = pat.sub(new, text)
        if new_text != text:
            atomic_write(p, new_text)
            changed += 1
            print(f"updated {p}")
    print(f"--- {changed} file(s) updated; {old} -> {new}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: rebrand_rename_module.py OLD NEW", file=sys.stderr)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
