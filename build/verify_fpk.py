#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""nct6683x fpk 自检：结构、权限、checksum、关键内容。

用法：python verify_fpk.py <xxx.fpk>
"""
import hashlib
import io
import re
import sys
import tarfile


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    fpk = sys.argv[1]
    errors = []
    with tarfile.open(fpk, "r:gz") as tar:
        members = {m.name: m for m in tar.getmembers()}

        for req in ("manifest", "app.tgz", "cmd/main", "cmd/uninstall_init",
                    "config/privilege", "config/resource",
                    "ICON.PNG", "ICON_256.PNG"):
            if req not in members:
                errors.append("缺少 %s" % req)

        # cmd/* 必须是 755
        for name in members:
            if name.startswith("cmd/") and not name.endswith("/"):
                mode = members[name].mode & 0o777
                if mode != 0o755:
                    errors.append("权限 %o %s（应为 755）" % (mode, name))

        # manifest checksum == md5(app.tgz)
        manifest_bytes = tar.extractfile(members["manifest"]).read().decode("utf-8")
        app_bytes = tar.extractfile(members["app.tgz"]).read()
        app_md5 = md5(app_bytes)
        m = re.search(r'(?m)^checksum\s*=\s*"?([0-9a-fA-F]+)"?', manifest_bytes)
        if not m:
            errors.append("manifest 无 checksum")
        elif m.group(1).lower() != app_md5:
            errors.append("checksum 不匹配 manifest=%s app.tgz=%s"
                          % (m.group(1), app_md5))
        ver = re.search(r'(?m)^version\s*=\s*"([^"]+)"', manifest_bytes)
        print("version:", ver.group(1) if ver else "?")

        # app.tgz 结构
        with tarfile.open(fileobj=io.BytesIO(app_bytes), mode="r:gz") as atar:
            anames = atar.getnames()
            tops = {n.split("/")[0] for n in anames}
            print("app.tgz 顶层:", sorted(tops))
            if "app" in tops:
                errors.append("app.tgz 顶层含 app/ 前缀")
            if "driver" not in tops:
                errors.append("app.tgz 缺少 driver/")
            if not any(t.startswith("nct6683x_") and t.endswith("-amd64")
                       for t in tops):
                errors.append("缺少 nct6683x_<kver>-amd64/ payload 目录")
            for n in anames:
                if n.split("/")[-1] in ("dkms.conf", "dkms.conf.am", "VERSION"):
                    errors.append("driver 内残留 %s" % n)
            if not any(n.endswith(".ko.xz") or n.endswith(".ko") for n in anames):
                errors.append("payload 无 .ko/.ko.xz")

        # 图标必须真 PNG
        for icon in ("ICON.PNG", "ICON_256.PNG"):
            if icon in members:
                head = tar.extractfile(members[icon]).read(4)
                if head != b"\x89PNG":
                    errors.append("%s 不是真 PNG（头 %s）" % (icon, head.hex()))

        # 关键逻辑进包（1.0.3 纯预编译：无自启）
        main_txt = tar.extractfile(members["cmd/main"]).read().decode("utf-8")
        if "copy_prebuilt" not in main_txt or "reload_module" not in main_txt:
            errors.append("cmd/main 缺少核心逻辑")
        if "install_bootload" in main_txt or "modules-load.d" in main_txt:
            errors.append("cmd/main 残留自启逻辑")
        un_txt = tar.extractfile(members["cmd/uninstall_init"]).read().decode("utf-8")
        if "updates/nct6683x" not in un_txt:
            errors.append("cmd/uninstall_init 缺少驱动清理逻辑")
        if "modules-load.d" in un_txt:
            errors.append("cmd/uninstall_init 残留自启清理")
        if "depmod" not in un_txt:
            errors.append("cmd/uninstall_init 缺少 depmod（刷新模块索引）")
        # install/upgrade 回调必须走 start（含可写校验），不能走 ensure
        for cb in ("cmd/install_callback", "cmd/upgrade_callback"):
            txt = tar.extractfile(members[cb]).read().decode("utf-8")
            if '"${SCRIPT_DIR}/main" start' not in txt:
                errors.append("%s 未调 main start" % cb)

    print("fpk md5:", md5(open(fpk, "rb").read()))
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
