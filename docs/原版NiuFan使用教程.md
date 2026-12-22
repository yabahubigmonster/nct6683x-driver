# 原版 NiuFan 使用本驱动调速教程

适用：fnOS x86_64，主板在 [README 支持列表](../README.md#支持的主板) 内；官方应用 **NiuFan（风扇控制，`niufan`）** 默认只读 NCT6683，改 `fanhardware.py` 里两处参数即可用本驱动调速。

> **实测说明**：本教程仅在 **ASRock Z370M Pro4** 上实机走通；其他主板尚未实测，请自行测试并自行承担风险。

> 对照版本：截至 2026-12-22，NiuFan 最新 `main` 与标签 V2.4.1-1、V2.4.1、V2.3.5 同为提交 `0247595`（`fanhardware.py` 的 nct6683 段一致，官方仍把 NCT6683 设为仅监控）。其他版本请以 `grep` 结果为准。
> NiuFan 由 LiuFudi 开发，GPL-3.0-or-later，<https://github.com/LiuFudi/NiuFan>。本教程只教你怎么改自己 NAS 上的这份应用，仓库不分发修改后的安装包。
>
> **建议交由 AI agent 协助修改**：本教程需要 SSH 登录 NAS 修改系统应用文件，步骤不多但手改容易出错。可以把本教程全文和 NAS 的访问方式交给支持终端操作的 AI agent，让它按「0 装驱动并验证 → 1 停用 NiuFan → 2 备份并改两处 → 3 启动」执行，改完再用 `diff` 和 `python3 -m py_compile` 复核；涉及硬件转速的操作，执行前请确认它只改了本教程列出的两处。

## 0. 先装好驱动并确认可写

1. 从本仓库 Releases 下载 `nct6683x-1.0.11-x86-fn.fpk`，在飞牛 **应用中心 → 手动安装**（或 `sudo appcenter-cli install-fpk nct6683x-1.0.11-x86-fn.fpk -v <卷号>`）。
2. SSH 登录 NAS（管理员账号），确认驱动已装载且可写节点存在：

```bash
lsmod | grep nct6683
for h in /sys/class/hwmon/hwmon*; do [ -f "$h/name" ] && echo "$h $(cat "$h/name")"; done | grep -E 'nct668[367]'
# 假设输出为 /sys/class/hwmon/hwmon3 nct6683
ls /sys/class/hwmon/hwmon3/pwm*_enable
```

能看到 `pwm1_enable` 等节点，说明可写驱动已接管（fnOS 当前 6.18 内核自带的只读版 `nct6683` 没有这些节点）。

- 看不到节点：先看 `uname -r`，包内 `nct6683x_<内核>-amd64/` 是否匹配；不匹配需要按 [fnOS打包与内核适配](fnOS打包与内核适配.md) 重新编译。
- 模块没加载或还是旧模块：执行 `sudo modprobe -r nct6683 2>/dev/null; sudo modprobe nct6683`，再看一次。

## 1. 停用原版 NiuFan

在应用中心里停用「风扇控制」；或 SSH：

```bash
sudo appcenter-cli stop niufan
```

## 2. 备份并修改 `fanhardware.py`

常见路径：`/var/apps/niufan/target/server/fanhardware.py`（按 fnOS 应用安装布局；不同版本或安装位置可能不同，找不到时用 `find` 定位）。

```bash
F=/var/apps/niufan/target/server/fanhardware.py
[ -f "$F" ] || F="$(sudo find /var/apps/niufan -name fanhardware.py -print -quit)"
echo "$F"
sudo cp -a "$F" "$F.bak-$(date +%Y%m%d)"
grep -n 'key="nct6683"' "$F"
```

用 `sudo nano "$F"` 或 `sudo vi "$F"` 打开，按上面的 `grep` 行号跳到 `key="nct6683"` 那一段（不同版本行号可能不同，以实际搜索结果为准）。**只改两处**：

```diff
         key="nct6683",
         label="Nuvoton NCT6683 / 6686 / 6687",
         prefixes=("nct6683", "nct6686", "nct6687"),
-        manual=1, auto=2,
-        controllable=False,
+        manual=1, auto=0,
+        controllable=True,
         modules=("nct6683",),
```

段末的 `note="内核 nct6683 驱动出于安全考虑……"` 只是界面上的说明文字，可以不改；想改的话换成一句「已使用 nct6683x 可写 PWM 驱动」之类的即可，注意别破坏引号与括号。

保存后做语法检查：

```bash
python3 -m py_compile "$F" && echo OK
```

## 3. 启动 NiuFan

应用中心启动「风扇控制」，或：

```bash
sudo appcenter-cli start niufan
```

打开界面进入「硬件检测 / 设置」：

- 控制器 NCT6683 应显示为可调速（不再是只读）。如果之前在只读状态下跑过硬件检测/标定，旧结果不会自动重算，请在界面点「主动检测」重新标定一次；每个 PWM 通道的「调速是否有效」以重新标定结果为准。
- 选好温度源、设置固定转速或曲线即可。

### 为什么是这两处

| 参数 | 官方原值 | 改成 | 原因 |
|---|---|---|---|
| `controllable` | `False` | `True` | 官方因主线 `nct6683` 禁写 PWM 而把这个控制器钉死为只读；换成可写驱动后要放开。 |
| `auto` | `2` | `0` | 本驱动的 `pwmN_enable` 只接受 `0`/`1`：`1` = 手动、`0` = 交还 EC/BIOS 自动控制（标准 hwmon ABI 的 `0` 是全速/不控制，本驱动含义不同）。写 `2` 会返回 `EINVAL`，自动模式每个控制周期都会写失败；恢复通道时若没有快照可还原，官方会退化为「手动 + 全速」，把风扇拉满。 |

## 4.（选做）ASRock Z370M Pro4：修 CH3 转速读数为 0

这块板上 SYSFAN2 的 PWM 是 `pwm3`，但转速信号在 `fan4`（`fan3` 是空接口）。官方按序号直配，CH3 能调速但转速永远显示 0，标定也会说「调速无效」。不影响其它通道。

若要修正，在同一个文件里找 `FanChannel.__init__` 里的这一行（不同版本行号可能不同，可用 `grep -n 'path_rpm = os.path.join' "$F"` 定位）：

```python
        self.path_rpm = os.path.join(hwmon, "fan%d_input" % index)
```

整行替换为：

```python
        rpm_index = index
        if index == 3:  # ASRock Z370M Pro4：SYSFAN2 的 PWM 是 pwm3，转速在 fan4
            try:
                with open("/sys/class/dmi/id/board_name") as _fh:
                    if "Z370M Pro4" in _fh.read():
                        rpm_index = 4
            except OSError:
                pass
        self.path_rpm = os.path.join(hwmon, "fan%d_input" % rpm_index)
```

改完同样 `python3 -m py_compile "$F"` 检查，再启动应用。其他主板不需要这一步。

> 「导出诊断日志」里 pwm3 那一行的转速仍可能显示 0（诊断代码按序号直接读 `fan3_input`），不影响实际调速与界面显示。

## 5. 回退与升级注意

- **回退**：停用应用 → 用备份覆盖回去（`sudo cp -a "$F.bak-日期" "$F"`）→ 启动。`*.bak-*` 文件在应用目录里不影响运行。
- **更新官方 NiuFan 会覆盖 `fanhardware.py`**，改动丢失：每次更新后执行
  `grep -n -A6 'key="nct6683"' "$F" | grep -E 'auto=|controllable='`
  正常应看到 `manual=1, auto=0,` 和 `controllable=True,`；若是原值就按第 2 步重改一遍。
- **卸载本驱动前，请先把 `fanhardware.py` 恢复原样**（或重装官方 NiuFan）：驱动没了 `pwmN_enable` 节点，但被改过的官方应用仍以为自己可写，写节点会失败。
- 修改系统文件有风险，请先备份；不要同时运行两个风扇控制应用抢同一组 PWM。

---

> 文档由 DeepSeek 协助编写。