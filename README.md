# nct6683x — NCT6683 可写 PWM 驱动

为 Nuvoton **NCT6683D / NCT6686D / NCT6687D** 硬件监控芯片提供 **PWM 写入** 能力的 Linux 内核驱动（模块名 `nct6683`）。

fnOS 当前 6.18 内核自带的 `nct6683` 驱动对 ASRock 主板只能读取温度、转速、电压，`pwmN` 是只读的，也没有 `pwmN_enable`。本驱动基于主线驱动和社区可写补丁 [branchmispredictor/asrock-nct6683](https://github.com/branchmispredictor/asrock-nct6683)，对 DMI 白名单内的 ASRock 主板开放 `pwmN` / `pwmN_enable` 写入，并补了两处安全收尾：

- **装载（probe）时清除 manual 位（仅 DMI 白名单可写 PWM 主板）**：白名单主板驱动加载后风扇默认交还 EC/BIOS 智能曲线；其它主板保持上游原有行为，本驱动不额外写 `FAN_CTRL_MODE`；
- **卸载（`.remove`）时同样清除 manual 位（仅 DMI 白名单可写 PWM 主板）**：白名单主板 `modprobe -r nct6683` 时把风扇交还 EC/BIOS，不会停在最后一次写入的固定占空比。

> 主线动态（2026-12-22 复查）：Linux `master` 的 `drivers/hwmon/nct6683.c` 自 2026-12-17 起开始为部分新主板（如 ASRock B850 Steel Legend WiFi、BC-250 等，以及部分 MSI NCT6687D，按 customer ID 白名单）加入原生 PWM 与 `pwmN_enable`，但尚未进入 v6.18 稳定版，fnOS 6.18.18 不包含；已实测的 ASRock Z370M Pro4 也未列入该批新增支持。另外，主线新版 `pwmN_enable` 是 `1 = 手动 / 2 = 自动`，与本驱动的 `1 = 手动 / 0 = 交还 EC/BIOS` 不同，不能把本教程的 `auto=0` 套到主线新版驱动上。

> 当前版本 **1.0.12**。fnOS 安装包内置 `6.18.18.c1186-trim`、`6.18.18.c1274-trim` 与 `6.18.51.c1346-trim` 三个内核的预编译模块，安装时按 `uname -r` 自动匹配；其他内核请自行编译（见 [docs/fnOS打包与内核适配.md](docs/fnOS打包与内核适配.md)）。

## 支持的主板

> **实测说明**：本驱动目前仅在 **ASRock Z370M Pro4** 上完成实测。下列其余主板来自上游 `asrock-nct6683` 的白名单与提交记录，作者未逐块实机验证，**请自行测试，风险自负**。
>
> 首次使用建议先停掉风扇控制应用，手动写入 `pwmN_enable` / `pwmN` 观察对应风扇转速是否变化，确认通道对应关系正常后再交给应用做曲线调节；测试时可先设一个较高占空比，确认能回退自动后再做低占空比测试。

驱动按 DMI 主板型号白名单开放可写 PWM 与 `pwmN_enable`（源码 `driver/nct6683.c` 的 `CUSTOMER_MATCHES_DMI_BOARD` 表）：

- ASRock B550 Taichi Razer Edition
- ASRock B550 Taichi
- ASRock B650I Lightning WiFi
- ASRock A620I Lightning WiFi
- ASRock X570 Creator
- ASRock TRX40 Creator
- ASRock B650E Steel Legend WiFi
- ASRock X670E Steel Legend
- ASRock Z890 Nova WiFi
- ASRock Z370M Pro4（**已实测**）

不在列表里的主板：不属于 `family_asrock_writable_pwm` 时不会出现 `pwmN_enable`；若芯片 customer ID 属于已知家族，驱动仍能读取传感器，否则默认不识别（可用 `insmod nct6683.ko force=1` / `modprobe nct6683 force=1` 强制识别，但不会因此获得 ASRock 白名单的写权限）。上游另保留了 `family_mitac_generic` 的 `pwmN` 写能力（没有 `pwmN_enable`），不在本驱动的 ASRock 调速支持范围内。

## 安装

### 方式一：fnOS（推荐）

从本仓库 Releases 下载 `nct6683x-<版本>-x86-fn.fpk`，然后任选一种：

- 飞牛 **应用中心 → 手动安装**，选择该 fpk；
- 或 SSH 执行 `sudo appcenter-cli install-fpk nct6683x-1.0.12-x86-fn.fpk -v <卷号>`。

安装脚本做的事：按当前 `uname -r` 找到包内的 `nct6683x_<内核>-amd64/nct6683.ko.xz`，复制到 `/lib/modules/<内核>/updates/nct6683x/`，`depmod`，先 `modprobe -r nct6683` 卸掉可能已加载的同名主线/旧版模块，再 `modprobe nct6683`，最后检查 `/sys/class/hwmon/hwmon*` 中 `name` 为 `nct6683` / `nct6686` / `nct6687` 的节点是否出现 `pwm*_enable`——没有匹配到可写节点会直接报安装失败，不会静默降级。

> 注：安装包不写入 `modules-load.d` 自启配置；安装/升级时立即加载模块，重启后若没有风扇控制应用调用 `modprobe nct6683`，请手动执行 `sudo modprobe nct6683`。

当前包内支持的内核见 `build/package/app/nct6683x_*-amd64/` 目录名；内核升级后需重新编译打包。

### 方式二：DKMS / 手动编译（其他发行版）

```bash
cd driver
sudo make dkms            # 需要 dkms 与当前内核头文件；会自动编译并安装
# 或手动编译并安装：
make -C /lib/modules/$(uname -r)/build M=$PWD modules
sudo install -D nct6683.ko /lib/modules/$(uname -r)/updates/nct6683x/nct6683.ko
sudo depmod -a
sudo modprobe -r nct6683 2>/dev/null; sudo modprobe nct6683
```

两个注意点：

- 模块名与主线相同（`nct6683`）。系统如果已加载主线只读版，`modprobe` 对同名已加载模块是 no-op，必须先 `sudo modprobe -r nct6683` 再加载。
- 如果之前用 DKMS 在 `updates/dkms/` 里装过旧模块，请先移除，避免与 `updates/nct6683x/` 的同名模块冲突（`depmod` 按目录字母序只取第一个）。

## 验证

```bash
lsmod | grep nct6683
grep -lE '^nct668[367]$' /sys/class/hwmon/hwmon*/name   # 找到 nct6683/nct6686/nct6687 的 hwmon 节点
HWMON=/sys/class/hwmon/hwmonX                    # 替换成上一步的节点
ls $HWMON/pwm*_enable                            # 白名单主板应列出 pwm1_enable ...
```

`pwmN_enable` 语义（**本驱动**）：

| 写入值 | 含义 |
|---|---|
| `1` | 手动模式：占空比由 `pwmN`（0–255）决定 |
| `0` | 交还 EC/BIOS 自动控制 |

其它值返回 `EINVAL`。标准 hwmon ABI 的 `0` 通常表示不控制/全速、`2` 表示自动；本驱动把 `0` 定义为交还 EC/BIOS 自动控制，原版 NiuFan 需要把 `auto` 改成 `0` 就是这个原因。

手动测试（**会改变当前风扇转速**）：

```bash
echo 1   | sudo tee $HWMON/pwm1_enable
echo 128 | sudo tee $HWMON/pwm1
cat $HWMON/fan1_input                             # 看转速是否变化（部分主板通道编号不对应，见教程）
echo 0   | sudo tee $HWMON/pwm1_enable            # 交还 EC/BIOS
```

## 卸载

- **fnOS 安装包**：应用中心卸载。向导里默认 `keep` 只删应用文件、保留驱动；把输入改成 `delete` 会删除所有内核的 `/lib/modules/*/updates/nct6683x/nct6683.ko(.xz)`、执行 `depmod` 并 `modprobe -r nct6683`，风扇交还 EC/BIOS。
- **手动安装**：

```bash
sudo modprobe -r nct6683          # 触发 .remove，风扇交还 EC/BIOS
sudo rm -rf /lib/modules/$(uname -r)/updates/nct6683x
sudo depmod -a
```

卸载后不要去 `modprobe nct6683` 把主线只读版再拉起来。

## 配合原版 NiuFan 使用

原版 NiuFan 把 NCT6683 固定当成只读控制器，改 `fanhardware.py` 里两处参数即可用本驱动调速：

👉 [原版 NiuFan 使用本驱动教程](docs/原版NiuFan使用教程.md)

## 从源码构建 fnOS 安装包

```powershell
cd build
python build_fpk.py package ..\dist\nct6683x-1.0.12-x86-fn.fpk
python verify_fpk.py ..\dist\nct6683x-1.0.12-x86-fn.fpk
```

需要 Python 3，不依赖 fnpack。内核升级后怎么重编模块、怎么加新内核载荷，见 [docs/fnOS打包与内核适配.md](docs/fnOS打包与内核适配.md)。

## 仓库结构

| 目录 | 内容 |
|---|---|
| `driver/` | 驱动源码（独立、可 DKMS / make 编译） |
| `build/` | fnOS fpk 打包源与脚本（`build_fpk.py`、`verify_fpk.py`、`package/`） |
| `docs/` | 原版 NiuFan 教程、fnOS 打包与内核适配 |
| `upstream/` | 上游源码快照（`branchmispredictor/asrock-nct6683` 提交 `e748f02` 的原始 tarball） |
| `NOTICE.md` | 上游来源、许可证与修改记录 |

## 许可

本仓库按 **GPL-2.0-or-later** 发布（仓库根 `LICENSE` 附 GPL v2 全文）。驱动源码来自 Linux 内核与 [branchmispredictor/asrock-nct6683](https://github.com/branchmispredictor/asrock-nct6683)，版权与修改声明见 [NOTICE.md](NOTICE.md)。

---

> 文档由 DeepSeek 协助编写。