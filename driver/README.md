# nct6683x 驱动源码

Nuvoton NCT6683D / NCT6686D / NCT6687D 的 Linux hwmon 驱动（模块名 `nct6683`），上游为 Linux 内核 + [branchmispredictor/asrock-nct6683](https://github.com/branchmispredictor/asrock-nct6683) `e748f02`，本目录是加入「probe / remove 清 manual 位」修改后的可独立编译版本。

## 构建

```bash
# 直接编译（需要当前内核的 headers：/lib/modules/$(uname -r)/build）
make
```

手动安装到 `updates/nct6683x`（与 fnOS 安装包一致的位置，删目录即可干净回落主线）：

```bash
sudo install -D nct6683.ko /lib/modules/$(uname -r)/updates/nct6683x/nct6683.ko
sudo depmod -a
sudo modprobe -r nct6683 2>/dev/null; sudo modprobe nct6683
```

或者用 DKMS（需要 `dkms` 包与内核头文件；通常装到 `/lib/modules/<内核>/updates/dkms/`，以本机 DKMS 配置为准）：

```bash
sudo make dkms
```

模块名与主线相同，`modprobe` 对已加载同名模块不会替换，必须先 `modprobe -r nct6683`。如果用 DKMS 装过，就不要再往 `updates/nct6683x/` 放一份同名模块（`depmod` 按目录字母序取第一个）。

## 模块参数

| 参数 | 类型 | 说明 |
|---|---|---|
| `force=1` | bool | 允许加载未知 customer ID 的主板（默认只识别已定义 customer ID 的芯片）；ASRock 可写 PWM 仍只对 DMI 白名单开放。 |
| `pwm_set_delay=<微秒>` | int | 每次写 PWM 后延时；给「写完立刻回读」的程序（如 fan2go）用。 |

## 支持的主板

源码 `CUSTOMER_MATCHES_DMI_BOARD` 白名单：ASRock B550 Taichi Razer Edition、B550 Taichi、B650I Lightning WiFi、A620I Lightning WiFi、X570 Creator、TRX40 Creator、B650E Steel Legend WiFi、X670E Steel Legend、Z890 Nova WiFi、Z370M Pro4。

> **实测说明**：仅 **ASRock Z370M Pro4** 经过实机测试；其余主板沿用上游白名单，未逐块实测，请自行测试并自行承担风险。

ASRock DMI 白名单（`family_asrock_writable_pwm`）暴露可写的 `pwmN` 与 `pwmN_enable`。上游还保留 `family_mitac_generic` 的 `pwmN` 写权限（没有 `pwmN_enable`），其它家族为只读。

## `pwmN_enable` 语义（本驱动）

- `1`：手动模式，`pwmN`（0–255）生效
- `0`：交还 EC/BIOS 自动控制

写其他值返回 `EINVAL`。模块 `probe` 与 `remove` 仅对 ASRock 白名单可写 PWM 主板（`customer_family == family_asrock_writable_pwm`，与 `pwmN_enable` 可见性同一判定）把所管理通道的 manual 位清零，所以这些主板加载后和卸载后风扇都由 EC/BIOS 控制；其它主板保持上游原有行为，本驱动不额外写 `FAN_CTRL_MODE`。

## 许可

GPL-2.0-or-later（仓库根 `LICENSE` 为 GPL v2 全文）；文件头保留 `SPDX-License-Identifier: GPL-2.0-or-later` 与 Guenter Roeck 版权声明。修改记录见仓库根目录 `NOTICE.md`。

---

> 文档由 DeepSeek 协助编写。