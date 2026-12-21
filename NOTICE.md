# 来源、许可证与修改说明

## 上游链条

| 层级 | 项目 | 作者 / 版权 | 许可证 |
|---|---|---|---|
| 1 | Linux 内核 `drivers/hwmon/nct6683.c` | Guenter Roeck `<linux@roeck-us.net>` | 文件头 SPDX：`GPL-2.0-or-later`（`MODULE_LICENSE("GPL")`） |
| 2 | [branchmispredictor/asrock-nct6683](https://github.com/branchmispredictor/asrock-nct6683) | 仓库作者 branchmispredictor 及贡献者；源码保留 Guenter Roeck 版权 | 仓库 `LICENSE` 为 GPL v2 全文，GitHub 识别为 GPL-2.0 |
| 3 | 本仓库 `nct6683x-driver` | 在层级 1、2 基础上的修改：见下文；打包脚本为原创 | GPL-2.0 |

上游快照：`upstream/asrock-nct6683-e748f02.tar.gz`，对应 [branchmispredictor/asrock-nct6683](https://github.com/branchmispredictor/asrock-nct6683) 提交 `e748f02`（2026-10-07，提交说明 "Added support for B650E Steel Legend WiFi (#14)"）。抓取时（2026-12-22）它是 upstream `main` 的最新提交。

## 本仓库相对上游 e748f02 的修改

功能改动全部集中在 `nct6683.c`（其余文件为打包脚本、文档、上游原样文件）：

1. **probe 时清除 manual 位**（2026-12-01）
   `nct6683_probe()` 在 `nct6683_setup_fans()` 之后，对 `have_pwm` 覆盖的 PWM 通道清 `NCT6683_REG_FAN_CTRL_MODE` 的 manual 位并写回寄存器。效果：模块加载完成后风扇默认由 EC/BIOS 智能曲线控制，直到有程序主动写入 `pwmN_enable=1`。
2. **新增 `.remove` 回调 `nct6683_remove()`**（2026-12-01）
   `modprobe -r nct6683` 时清 manual 位并写回寄存器，把风扇交还 EC/BIOS。否则卸载时若处于 manual 模式，manual 位残留会让风扇停在最后一次写入的固定占空比而不是 BIOS 曲线，有导致过热风险。
3. **注释更新**（2026-12-01，2026-12-22）
   文件头保留 GPL-2.0 第 2(a) 条要求的「已修改」声明；2026-12-22 公开仓库整理时仅把署名表述从内部应用名改为 `nct6683x`，并补注修改明细见本文件。**无代码改动**。

> 说明：fnOS 安装包内 `build/package/app/nct6683x_6.18.18.*-amd64/nct6683.ko.xz` 两个预编译模块由上述功能代码编译，与当前 `driver/nct6683.c` 只差文件头注释。

## 本仓库原创部分

- fnOS 安装包骨架与脚本：`build/package/cmd/*`、`build/package/wizard/uninstall`、`build/package/manifest`、`build/package/config/*`、图标、`build/build_fpk.py`、`build/verify_fpk.py`
- 仓库文档（`README.md`、`docs/*`、本文件）

以上原创部分以 GPL-2.0 发布（与整仓一致）。

`build_fpk.py` / `verify_fpk.py` 及 `cmd/*` 头部带 `SPDX-License-Identifier: GPL-2.0-or-later`。

## GPL 合规要点（发布时自查）

- [x] 仓库根目录带 `LICENSE`（GPL v2 全文），`driver/`、`build/package/app/driver/` 内也各带一份 `LICENSE`。
- [x] `nct6683.c` 保留 Guenter Roeck 版权声明与 `SPDX-License-Identifier: GPL-2.0-or-later`。
- [x] 修改过的文件带「已修改」声明与日期（`nct6683.c` 文件头、本文件）。
- [x] 发布预编译 `.ko` / `.fpk` 时，对应源码在仓库同一 tag 中可获取；`.fpk` 内的 `app/driver/` 也随包附带源码与 `LICENSE`。
- [ ] 不要删除本文件、`LICENSE` 或源码版权头；分发包中不要加入额外限制条款。

## 关于原版 NiuFan（不在本仓库分发）

原版 NiuFan（[LiuFudi/NiuFan](https://github.com/LiuFudi/NiuFan)）遵循 **GPL-3.0-or-later**，版权归 LiuFudi。本仓库**不包含也不分发** NiuFan 源码或修改后的安装包；`docs/原版NiuFan使用教程.md` 只说明用户如何修改自己 NAS 上已安装的官方应用（自用修改，不涉及再分发），其中引用的少量官方代码片段版权归 LiuFudi，按 GPL-3.0-or-later 使用。

---

> 文档由 DeepSeek 协助编写。