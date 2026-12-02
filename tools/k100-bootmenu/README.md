# K100 开机菜单模块

让 REDMI K100 每次开机都先显示 iOS / Android 选择菜单。这是一个 KernelSU／SukiSU／Magisk 模块，装在 Android 里。

## 1. 为什么需要

开机菜单在 `boot_a`，Android 在 `b` 槽。菜单选「Android」时会把活动槽位切到 `b` 再重启，之后从 Android 关机或重启，手机都直接进 Android，不再经过菜单。

K90 上可以在 Android 里用 `bootctl set-active-boot-slot 0` 切回，K100 不行：

- Android 17 没有 `/system/bin/bootctl`。
- SukiSU 自带的 `bootctl` 走 HIDL 1.0，报 `Error getting bootctrl v1.0 module.`。
- 系统里只注册了 AIDL 服务 `android.hardware.boot.IBootControl/default`。

## 2. 做法

`service.sh` 等 `sys.boot_completed=1` 后再等 10 秒，确认当前是 `b` 槽，就用 `service call` 调 AIDL 的 `setActiveBootSlot(0)` 把活动槽位改回 `a`。结果写进模块目录的 `last.log`。

| 事务码 | 方法 | 2026-12-02 K100 实测返回 |
|---|---|---|
| 1 | `getActiveBootSlot()` | 调用前 `1`，调用后 `0` |
| 2 | `getCurrentSlot()` | `1` |
| 3 | `getNumberSlots()` | `2` |
| 5 | `getSuffix(0)`／`getSuffix(1)` | `_a`／`_b` |
| 9 | `setActiveBootSlot(0)` | 状态 `0`（成功） |

事务码按 AIDL 接口的方法顺序编号，先用表中的只读调用核对过返回值，再使用 `9`。

`setActiveBootSlot` 由高通启动控制 HAL 执行，和 LK 的 `fastboot set_active a` 一样会同步各 LUN 的 GPT 槽位属性。调用后 `boot_a` 的重试次数为 7、启动成功标记为 0；loader 每次启动都会把自己的槽位属性重写为正常值，重试次数不会耗尽。

## 3. 安装

```sh
python3 tools/k100-bootmenu/pack.py -o k100_bootmenu.zip
adb -s "$ANDROID_SERIAL" push k100_bootmenu.zip /data/local/tmp/
adb -s "$ANDROID_SERIAL" shell su -c '/data/adb/ksud module install /data/local/tmp/k100_bootmenu.zip'
```

也可以把 zip 拷到手机上，在 SukiSU 或 Magisk 管理器里安装。重启 Android 后生效，卸载在管理器里删除模块即可。

## 4. 使用

- 什么都不按：菜单倒计时结束进入 iOS（未连电脑 5 秒，连着电脑 15 秒）。
- 进 Android：菜单出现后按音量下键选中 Android，再按电源键确认。
- Android 启动后约 10 秒内断电或强制重启时，模块还没运行，下次会直接进 Android。正常开机一次后再重启即可回到菜单。

## 5. 验证

2026-12-02 在 K100 上按以下顺序验证，全程无人工按键：

1. 安装模块后从 Android 重启，19 秒后 `xnuloader` 枚举，即进入菜单。
2. `fastboot -s xnuloader oem android` 走菜单选 Android 的同一路径（`slot_set_active_other()`），Android 正常启动，当前槽 `_b`。
3. `last.log` 显示 `setActiveBootSlot` 返回成功，`getActiveBootSlot` 读回 `0`。
4. 再从 Android 重启，回到菜单，倒计时结束进入 iOS 桌面。
