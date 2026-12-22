# fnOS 打包与内核适配

说明怎么从源码打出 `nct6683x-<版本>-x86-fn.fpk`，以及 fnOS 内核升级后怎么重编预编译模块。

## 包结构

```
build/
├── build_fpk.py          本地打包（纯 Python，不依赖 fnpack）
├── verify_fpk.py         产物自检
└── package/              fpk 源目录
    ├── manifest          appname / version / desc / changelog / checksum（打包时写入）
    ├── ICON.PNG / ICON_256.PNG
    ├── cmd/              生命周期脚本（main / install_callback / uninstall_init ...）
    ├── config/           privilege、resource
    ├── wizard/uninstall
    └── app/              app.tgz 的内容（解压到 TRIM_APPDEST）
        ├── driver/       驱动源码清理版（随包做 GPL 合规与排障，不参与运行）
        └── nct6683x_<uname -r>-amd64/nct6683.ko.xz   按内核版本分目录的预编译模块
```

- 包里可以有多个 `nct6683x_<内核>-amd64/` 目录，`cmd/main` 的 `payload_dir()` 按当前 `uname -r` 选目录，没有匹配目录就报安装失败。
- 目录名格式固定：`nct6683x_<内核版本>-amd64`（`-amd64` 前是连字符，写成下划线会找不到）。
- 安装位置：`/lib/modules/<内核>/updates/nct6683x/nct6683.ko.xz`。`updates/` 下任意子目录都优先于主线 `kernel/drivers/hwmon/`；不碰主线目录，删掉即回落主线只读版。
- `app.tgz` 顶层是 `driver/` 与 `nct6683x_*`（没有 `app/` 前缀）。

## 本地打包与自检

在 `build/` 目录下（Windows PowerShell / Linux 均可）：

```powershell
python build_fpk.py package ..\dist\nct6683x-1.0.11-x86-fn.fpk
python verify_fpk.py ..\dist\nct6683x-1.0.11-x86-fn.fpk
```

`build_fpk.py` 会现场打 `app.tgz`、算 MD5 写入 fpk 内 `manifest` 的 `checksum`（不回写源目录里的 manifest）。

`verify_fpk.py` 检查：必需文件、`cmd/*` 权限 755、`checksum == md5(app.tgz)`、`app.tgz` 无 `app/` 前缀且含 `driver/` 与 `nct6683x_*-amd64/`、`driver/` 内无 `dkms.conf`/`dkms.conf.am`/`VERSION`、图标是真 PNG、install/upgrade 回调走 `main start`、卸载脚本含 `depmod` 且无 `modules-load.d` 自启残留。

## 内核升级后重编模块

模块与内核版本强绑定（`vermagic` 必须完全一致），fnOS 升级内核后旧 payload 不会被加载，需要按新内核重编：

1. **取 headers 和 config**（在目标 fnOS 机上）：

   ```bash
   KVER=$(uname -r)
   tar -czf /tmp/headers-$KVER.tar.gz -C /usr/src linux-headers-$KVER
   cp /boot/config-$KVER /tmp/config-$KVER
   ```

   fnOS 的 headers 来自配套 dpkg 包 `linux-headers-<内核>`；`.config` 不在 headers 目录里，要单独拿 `/boot/config-<内核>`。

2. **编译**（需要另一台 Linux x86_64 机器；目标 fnOS 上通常没有 gcc/make）：

   ```bash
   tar xzf headers-<KVER>.tar.gz -C /usr/src/      # 或解到任意目录
   # 需要写 /usr/src 权限时加 sudo
   sudo cp config-<KVER> /usr/src/linux-headers-<KVER>/.config
   cd driver
   make -C /usr/src/linux-headers-<KVER> M=$PWD CC=gcc-12 modules
   ```

   - **本次 6.18 内核载荷使用 `gcc-12` 编译**：内核开了 `CONFIG_INIT_STACK_ALL_ZERO`（CFLAGS 带 `-ftrivial-auto-var-init=zero`），gcc 11 不认这个选项；新内核请按 `/proc/version` 或内核构建信息确认对应工具链。
   - 编译机不需要和目标机同发行版，但内核版本、配置与 vermagic 必须一致；headers 包自带 `Module.symvers`、`include/config/auto.conf` 与预编译 modpost，编外部模块够用。

3. **压缩并放入 payload 目录**：

   ```bash
   # 以下在仓库根目录执行（如果还在 driver/，先 cd ..）
   python3 -c "import lzma; d=open('driver/nct6683.ko','rb').read(); open('driver/nct6683.ko.xz','wb').write(lzma.compress(d, preset=6))"
   # 或：xz -6 -c driver/nct6683.ko > driver/nct6683.ko.xz
   mkdir -p build/package/app/nct6683x_<KVER>-amd64
   cp driver/nct6683.ko.xz build/package/app/nct6683x_<KVER>-amd64/
   ```

   校验 vermagic 与目录名一致后再打包（`modinfo nct6683.ko | grep vermagic`，或在构建机 `strings`/Python 读 `vermagic=` 字段）。写进 `vermagic` 的版本不等于目录名里的 `<KVER>` 时，装上去必然失败。

4. **升版本号**：改 `build/package/manifest` 的 `version`、`desc`（写清支持的内核列表）、`changelog`；同步更新 `README.md` 的支持内核说明。

5. 打包 + 自检（见上）。

## 安装包运行逻辑（排障用）

- `cmd/main start`：拷贝匹配的 `nct6683.ko.xz` 到 `updates/nct6683x/` → `/sbin/depmod` → `/sbin/modprobe -r nct6683`（先卸可能已加载的同名主线模块）→ `/sbin/modprobe nct6683` → 在 `/sys/class/hwmon/hwmon*` 中找 `name` 为 `nct6683` / `nct6686` / `nct6687` 的节点并确认存在 `pwm*_enable`。`depmod` 失败或最终找不到带 `pwm*_enable` 的节点都会返回非 0，安装回调据此报安装失败（`modprobe` 返回非 0 时脚本记录日志后继续检查可写节点）。
- `cmd/main stop`：空操作（不卸载模块；应用本身无守护进程）。
- `cmd/uninstall_init`：向导字段 `wizard_data_action` 为 `keep`（默认）只删应用文件；为 `delete` 时删除 `/lib/modules/*/updates/nct6683x/` 下所有内核的 `nct6683.ko(.xz)`，执行 `depmod`、`modprobe -r nct6683`，**不**重载主线。
- 不自带开机自启：安装包不写 `modules-load.d`，模块也不依赖 udev 自动匹配；安装/升级回调会执行 `main start` 立即加载。重启或卸载重装后若未加载，需由风扇控制应用调用 `modprobe nct6683` 或手动执行 `sudo modprobe nct6683`。

## 常见问题

| 现象 | 排查 |
|---|---|
| 安装报「无适配 <内核> 的预构建模块」 | `uname -r` 不在包内 payload 目录列表中，按上节重编 |
| 安装成功但没 `pwm*_enable` | 是否误加载主线只读版：`lsmod \| grep nct6683`、`modinfo nct6683 \| grep filename` 看路径是否在 `updates/nct6683x/` |
| 重装后不能写 | 先 `sudo modprobe -r nct6683` 再重装；检查 `updates/dkms/` 是否留有旧模块（`depmod` 按目录字母序，dkms 排在 nct6683x 前） |
| 升级 fnOS 后驱动失效 | 内核变了，旧 `vermagic` 不匹配，重编新内核 payload 后发新版本 |
| `driver/` 的 Makefile 与仓库根不同 | 随包的 `app/driver/Makefile` 只保留编译目标（没有 DKMS 目标）；需要 DKMS 请用仓库根 `driver/`，目标机上直接 `make` 或 `make -C /lib/modules/$(uname -r)/build M=$PWD modules` 仍可编译 |

---

> 文档由 DeepSeek 协助编写。