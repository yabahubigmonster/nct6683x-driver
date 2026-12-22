# nct6683x 驱动源码（随安装包附带）

本目录与安装包里的 `nct6683.ko.xz` 对应，用于满足 GPL-2.0 对二进制分发附带对应源码的要求。

- 完整说明、主板支持列表、`pwmN_enable` 语义、修改记录：见源码仓库 `nct6683x-driver` 的 `README.md` 与 `NOTICE.md`。
- 在目标机上手动编译（需要当前内核头文件 `/lib/modules/$(uname -r)/build`）：

```bash
make -C /lib/modules/$(uname -r)/build M=$PWD modules
```

- 许可：GPL-2.0-or-later（同目录 `LICENSE` 为 GPL v2 全文，文件头保留 `SPDX-License-Identifier: GPL-2.0-or-later` 与 Guenter Roeck 版权声明）。

---

> 文档由 DeepSeek 协助编写。