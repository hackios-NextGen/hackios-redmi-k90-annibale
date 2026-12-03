# hackios-redmi-k90-annibale（`k100` 分支）— REDMI K100 上的 iOS 26

本分支把 [iola1999/hackios-redmi-k90-annibale](https://github.com/iola1999/hackios-redmi-k90-annibale) 的 REDMI K90 移植适配到 **REDMI K100（SM8750，代号 `warsaw`）**。真机运行未修改的 iOS 26.6.2（23G90，取自 iPhone 17）和 XNU 12377 内核，Android 保留在另一个槽位，开机时在菜单里选择进入哪个系统。

K100 与 K90 是同一代主板平台：保留内存布局、触摸、电池与充电芯片、Wi-Fi 芯片和相机传感器都相同。本分支只处理两者的差别，其余功能沿用上游 v0.2.6。项目仍在实验阶段，K100 版目前只在一台手机上验证过。

## 1. 当前进展

以下为 2026-12-02 在 K100 真机上的验证结果。上游在 K90 上的完整功能清单见[上游仓库](https://github.com/iola1999/hackios-redmi-k90-annibale)。

| 方面 | K100 状态 |
|---|---|
| 启动与双系统 | 开机菜单可选 iOS 26、Android 和 Fastboot 诊断，音量键选择、电源键确认，倒计时结束默认进入 iOS；loader 在 `a` 槽，Android 在 `b` 槽。装上 [K100 开机菜单模块](tools/k100-bootmenu/README.md) 后，从 Android 关机或重启也会回到菜单 |
| 桌面 | 简体中文锁屏与主屏正常，灵动岛常驻药丸位置正确；其余系统应用沿用上游状态，未在 K100 上逐项复测 |
| 图形与显示 | iOS 画面 `1206×2622` 由 DPU 硬件缩放放大到面板的 `1280×2772`，`120 Hz`；自动滑屏测试中显示驱动每帧耗时约 2.3 ms，帧间隔中位数 9 ms |
| 触摸与按键 | 触摸、电源键、音量键可用 |
| 电池 | 电量与充电状态显示正常 |
| 蓝牙 | 可以扫描到周围设备 |
| Wi-Fi | 固件加载成功（板级文件 `bd_p12x.elf`）；国家码 CN，2.4 GHz 1–13 信道与 5 GHz 都会扫描。5 GHz 的 36–165 信道接收与 Android 相差 2 dB 以内，36 信道可加入并上网（需启动参数 `pcie_pins=154h`，见下文） |
| 相机 | 未移植：上游的相机配置只认 K90 相机模组文件，K100 合成时用 `--no-camera` 关闭 |
| 声音、触觉、传感器、视频 | 未在 K100 上测试 |

## 2. 相对 K90 版的改动

| 改动 | 位置 |
|---|---|
| UEFI 平台包 `warsawPkg`：匹配 SM8750 v2 的基础设备树（K90 为 v1），用 XBL 点亮的 `1280×2772` 帧缓冲显示 | Mu-Silicium，尚未公开 |
| loader 开机菜单副标题改为 REDMI K100 | 内核 fork `b6103cd` |
| DPU 缩放器支持放大（启动参数 `fb_dpu_scale=1`） | 内核 fork `d26fb16` |
| 灵动岛遮罩改在缓存内存的临时行上处理 | 内核 fork `b42be73` |
| GitHub Actions 在 macOS 运行器上编译内核，并先跑帧缓冲宿主测试 | 内核 fork `.github/workflows/kernel.yml` |
| Wi-Fi 国家码设为 CN、不做 11d 扫描（扫描从约 7 秒降到 0.5–1.6 秒，wifid 开始扫 5 GHz），6 GHz 信道不报给 iOS | 内核 fork `3716dc9` |
| CN 下把 5 GHz 补回交给固件的信道表（ath12k 按 6 GHz 规则定范围，CN 没有 6 GHz） | 内核 fork `b150959` |
| 启动参数 `pcie_pins=154h`：Wi-Fi 上电前把 TLMM 154 拉高，修好 5 GHz 的 36–64 信道 | 内核 fork `0687ebf` |
| 合成脚本新增 `--wifi-board`（指定 Wi-Fi 板级文件）和 `--no-camera` | 本仓库 `tools/release/assemble.py` |
| Android 侧模块：Android 启动后把活动槽位改回开机菜单，不接电脑也能回 iOS | 本仓库 [tools/k100-bootmenu](tools/k100-bootmenu/README.md) |
| 性能排查与真机迭代规则 | [AGENTS.md 第 9 节](AGENTS.md#9-性能排查与真机迭代效率必须遵守) |

5 GHz 的 36–64 信道原来在 iOS 下完全收不到信号，同一台手机的 Android 能收到。原因是 TLMM 154：Android 一直把这个脚设为输出高电平，它的设备树里却没有节点用到它；iOS 启动后它停在复位状态（输入、下拉），5 GHz 低频段的射频通路就断了。内核 fork 的 `0687ebf` 加了启动参数 `pcie_pins`，在 Wi-Fi 上电前把列出的引脚设成输出，K100 的启动参数要带 `pcie_pins=154h`。排查中排除了板级数据文件、固件、regdb、单／双 MAC 模式、冷启动射频校准（`k100-wifi5g` 分支）、Wi-Fi 供电、内存频率、共存串口和基带（`k100-modem5g` 分支，`modem=3 modem_offline=1` 能在 K100 上启动基带，对这个问题没有影响）。

K100 屏幕比 iOS 画面大，而上游的 DPU 缩放只支持缩小，最初只能靠 CPU 软件放大，画面明显卡顿。DPU 支持放大后每帧仍要约 16 ms，原因是灵动岛遮罩直接在写合并映射的显存上逐像素读改写。这类内存 CPU 写入很快，读回却不经缓存，每帧约 4.7 万次读取。遮罩改在缓存内存里处理后，每帧耗时降到约 2.3 ms。

## 3. 安装

K100 的 UEFI 平台包和引导外壳镜像还没公开，目前无法只靠本仓库独立复现。公开后会补全步骤，下面先列出与上游[体验说明](docs/user-guide.md)不同的地方。

- 手机：已解锁 bootloader 并获取 root 的 REDMI K100；首次安装要从 Android 的 `userdata` 划出 iOS 系统盘和数据盘，写分区前先备份个人数据。
- 内核：使用内核 fork `k100` 分支的 GitHub Actions 产物 `xnu12377-k100-macos-26-intel`，替换 Release 里的内核。
- 合成：`assemble.py` 加上 `--wifi-board bd_p12x.elf --no-camera`，启动参数在上游基础上加 `fb_dpu_scale=1`。
- 引导外壳：用 `warsawPkg` 编译的 UEFI 与 loader，构建方法同 [annibale UEFI 与 loader 镜像构建](docs/analysis/annibale-uefi-build.md)。

- Android 侧：安装 [K100 开机菜单模块](tools/k100-bootmenu/README.md)（KernelSU／SukiSU／Magisk 均可）。

切换系统的方法：

- 每次开机先显示菜单，什么都不按，倒计时结束进入 iOS。
- 进 Android：菜单出现后按音量下键选中「Android」，再按电源键确认。
- 从 Android 回 iOS：直接重启或关机再开机，模块已把下次启动改回菜单。
- 没装模块时，Android 里的 `bootctl` 无法切换 K100 的槽位，只能接电脑执行 `adb reboot bootloader`、`fastboot set_active a` 和 `fastboot reboot`。

## 4. 开发

没有 Mac 时，内核在 GitHub Actions 上编译：推送到内核 fork 的 `k100` 分支会自动构建，有缓存时只改驱动文件约 4 分钟出结果。测试载荷在本机生成，经 loader 从内存运行，不动 `boot_a`；测量用 `anntouch` 合成手势并解析内核日志，不需要手动操作手机。具体规则见 [AGENTS.md 第 9 节](AGENTS.md#9-性能排查与真机迭代效率必须遵守)。

有 Mac 时从源码构建内核、用户态和引导镜像的步骤见[开发指南](docs/development.md)。排查前先读[排查与协作手册](docs/plan/debugging-and-collaboration.md)和[真机调试手册](docs/plan/device-test-playbook.md)。

- [文档入口](docs/README.md)：[待办与候选](docs/backlog/README.md)、[进度表](docs/plan/2026-10-23-tracking.md)、[架构总览](docs/plan/architecture.md)、[路线图](docs/plan/2026-10-26-roadmap.md)，以及调研与实测（`docs/analysis/`）、运行记录（`docs/progress/`）。这些文档来自上游，记录的是 K90 上的开发过程。
- `tools/`：主机脚本，无人值守测试见 [k90auto 说明](tools/k90auto/README.md)，生成 Release 与本地合成见 `tools/release/`。
- 原生 FairPlay 与 App Store 不在项目目标内，见[可行性调研](docs/analysis/2026-11-27-fairplay-appstore-feasibility.md)。

## 5. 仓库

| 仓库 | 内容 | 分支 |
|---|---|---|
| [hackios-NextGen/hackios-redmi-k90-annibale](https://github.com/hackios-NextGen/hackios-redmi-k90-annibale) | 本仓库：文档、脚本，以及子模块的版本 | `k100` |
| [hackios-NextGen/hackios-xnu-kernel](https://github.com/hackios-NextGen/hackios-xnu-kernel) | XNU、loader、Metal 驱动（含 K100 改动） | `k100` |
| [iola1999/hackios-xnu-userland](https://github.com/iola1999/hackios-xnu-userland) | 用户态适配、镜像与图形工具 | `k90-port` |
| [iola1999/TrollStore](https://github.com/iola1999/TrollStore) | TrollStore 应用安装器（iOS 26 / K90 移植分支） | `k90-port` |
| [iola1999/hackios-mu-silicium](https://github.com/iola1999/hackios-mu-silicium) | loader 镜像里的 UEFI（K100 的 `warsawPkg` 尚未公开） | `k90-port` |

本分支基于 [iola1999](https://github.com/iola1999) 的 REDMI K90 移植，以及 [OOSEX GANG](https://github.com/oosexgang) 的 [HackiOS](https://github.com/oosexgang/hackios-xnu-kernel) 内核与用户态仓库。UEFI 基于 [Project Silicium](https://github.com/Project-Silicium) 的 Mu-Silicium。原有许可证和版权声明保留在各仓库中。仓库不含 iOS 文件与手机厂商固件，这些由使用者从自己的 IPSW 和手机中取得。

顶层仓库的原创脚本和文档采用 MIT 许可证。分发副本或实质性部分时，须保留版权声明和许可声明。子模块和第三方材料的许可见各自的版权文件。[顶层许可证](LICENSE)
