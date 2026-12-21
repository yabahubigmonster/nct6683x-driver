#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""在本地构建 nct6683x 的 fpk，不依赖飞牛自带的 fnpack。

fpk 结构（与官方产物一致）：
    app.tgz            应用载荷（driver/ 源码 + nct6683x_<内核>-amd64/ 预编译模块）
    cmd/*              生命周期脚本
    config/*           权限与资源声明
    ICON.PNG
    ICON_256.PNG
    manifest           含 checksum = md5(app.tgz)
    wizard/*

用法：python build_fpk.py [源目录=package] [输出=nct6683x.fpk]
"""

import hashlib
import io
import os
import re
import sys
import tarfile
import time

SOURCE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "package")
OUTPUT = os.path.abspath(
    sys.argv[2] if len(sys.argv) > 2 else "nct6683x.fpk")

MTIME = int(time.time())
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_SUFFIX = (".pyc", ".pyo", ".bak", ".bak2", ".bak3", ".orig")


def is_exec(rel):
    top = rel.split("/")[0]
    if top == "cmd":
        return True
    return rel.endswith((".py", ".sh"))


def mode_for(rel, is_dir):
    if is_dir:
        return 0o755
    return 0o755 if is_exec(rel) else 0o644


def walk(base):
    """按字典序返回相对路径（目录在前，递归）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = os.path.relpath(dirpath, base).replace(os.sep, "/")
        if rel_dir != ".":
            out.append(rel_dir)
        for name in sorted(filenames):
            if name.endswith(SKIP_SUFFIX):
                continue
            rel = name if rel_dir == "." else rel_dir + "/" + name
            out.append(rel)
    return out


def add_entry(tar, base, rel, blob=None):
    full = os.path.join(base, rel)
    is_dir = os.path.isdir(full)
    info = tarfile.TarInfo(rel)
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = MTIME
    info.mode = mode_for(rel, is_dir)
    if is_dir:
        info.type = tarfile.DIRTYPE
        info.size = 0
        tar.addfile(info)
        return
    if blob is None:
        with open(full, "rb") as fh:
            blob = fh.read()
    info.size = len(blob)
    tar.addfile(info, io.BytesIO(blob))


def build_app_tgz(app_dir):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for rel in walk(app_dir):
            add_entry(tar, app_dir, rel)
    return buf.getvalue()


def main():
    app_dir = os.path.join(SOURCE, "app")
    if not os.path.isdir(app_dir):
        sys.exit("找不到 %s" % app_dir)

    app_bytes = build_app_tgz(app_dir)
    digest = hashlib.md5(app_bytes).hexdigest()
    print("app.tgz  %d 字节  md5=%s" % (len(app_bytes), digest))

    manifest_path = os.path.join(SOURCE, "manifest")
    manifest = open(manifest_path, encoding="utf-8").read()
    new_manifest, count = re.subn(
        r"(?m)^(checksum\s*=\s*).*$",
        lambda m: m.group(1) + digest, manifest)
    if count == 0:
        new_manifest = manifest.rstrip("\n") + "\nchecksum              = %s\n" % digest
    manifest_bytes = new_manifest.encode("utf-8")

    top_dirs = []
    top_files = []
    for name in sorted(os.listdir(SOURCE)):
        if name in SKIP_DIRS or name in ("app", "manifest"):
            continue
        full = os.path.join(SOURCE, name)
        (top_dirs if os.path.isdir(full) else top_files).append(name)

    order = [d for d in ("cmd", "config") if d in top_dirs]
    tail = [d for d in top_dirs if d not in ("cmd", "config")]

    with tarfile.open(OUTPUT, "w:gz", format=tarfile.GNU_FORMAT) as tar:
        info = tarfile.TarInfo("app.tgz")
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        info.mtime = MTIME
        info.mode = 0o644
        info.size = len(app_bytes)
        tar.addfile(info, io.BytesIO(app_bytes))

        for d in order:
            info = tarfile.TarInfo(d)
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            info.mtime = MTIME
            info.type = tarfile.DIRTYPE
            info.mode = 0o755
            info.size = 0
            tar.addfile(info)
            for rel in walk(os.path.join(SOURCE, d)):
                add_entry(tar, SOURCE, d + "/" + rel)
        for name in top_files:
            if name in ("ICON.PNG", "ICON_256.PNG"):
                add_entry(tar, SOURCE, name)

        info = tarfile.TarInfo("manifest")
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        info.mtime = MTIME
        info.mode = 0o644
        info.size = len(manifest_bytes)
        tar.addfile(info, io.BytesIO(manifest_bytes))

        for d in tail:
            info = tarfile.TarInfo(d)
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            info.mtime = MTIME
            info.type = tarfile.DIRTYPE
            info.mode = 0o755
            info.size = 0
            tar.addfile(info)
            for rel in walk(os.path.join(SOURCE, d)):
                add_entry(tar, SOURCE, d + "/" + rel)

    size = os.path.getsize(OUTPUT)
    with open(OUTPUT, "rb") as fh:
        md5 = hashlib.md5(fh.read()).hexdigest()
    print("输出    %s" % OUTPUT)
    print("大小    %d 字节 (%.2f MB)" % (size, size / 1048576.0))
    print("md5     %s" % md5)


if __name__ == "__main__":
    main()
