# TapTap ScreenQA Patch

非官方补丁：让 [TapTap](https://github.com/KieronQuinn/TapTap) 1.6.2 在 Android 14+ 上保持前台服务，并把双击动作指向 [ScreenQA](https://github.com/EEElysia1111/ScreenQA)。

> 本项目与 TapTap 作者、DeepSeek 均无隶属关系。仅用于个人学习和辅助复习。

> 这套修订尚未发布。新版 TapTap 必须声明 `com.dsh.screenqa.permission.CAPTURE`，并和新版 ScreenQA 使用同一可信签名。历史 v1.0.0 安装包缺少该声明。已有安装不兼容时请保留原安装和数据，使用 ScreenQA 磁贴或设置页的识别按钮。

## 预构建 APK

Release v1.0.0 提供：

- `TapTap-patched-v1.0.0.apk`：已签名，可直接安装
- `TapTap-ScreenQA-Patch-v1.0.0-source.zip`：对应完整源码（GPL-3.0）

下载页：https://github.com/EEElysia1111/TapTap-ScreenQA-Patch/releases/tag/v1.0.0

APK SHA-256：`44cd1f57d4af381d431b5c61d5684d011eaf11bb223924b617b37c045476f8a3`  
签名证书：`CN=TapTap ScreenQA Patch, O=EEElysia1111, C=CN`

不同签名不能覆盖安装。测试时建议使用独立设备，勿为试用补丁而清除已有应用数据。

## 为什么需要补丁

官方 TapTap 1.6.2 在 Android 14+ 有两个问题：

1. `TapTapForegroundService` 调用 `startForeground` 时使用 `FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE`，但 Manifest 声明的是 `specialUse`。类型不匹配会抛异常并被 `startForegroundCompat` 吞掉，服务没有真正进入前台，离开 TapTap 后容易被 MIUI/HyperOS 冻结。
2. `LaunchAppAction.isAvailable()` 在目标应用已打开时返回 `false`，导致双击动作只生效一次，日志里出现 `No available actions`。

另外，官方动作是 `startActivity`，在 MIUI 上可能被后台 Activity 限制拦截；补丁改成向 ScreenQA 发广播。

## 补丁内容

| 文件 | 修改 |
| --- | --- |
| `patches/0001-foreground-service-type.patch` | `CONNECTED_DEVICE` → `SPECIAL_USE` |
| `patches/0002-launch-app-broadcast.patch` | 仅为 ScreenQA 开放重复触发。校验权限和同签名后定向发给接收器，Android 14 及以上共享身份 |
| `patches/0003-default-screenqa-action.patch` | 默认双击动作设为 `LAUNCH_APP` + `com.dsh.screenqa` |
| `patches/0004-capture-permission.patch` | 在 Manifest 声明配套的签名级权限 |

没有修改手势识别、传感器、模型或其他动作。

## 构建

使用 JDK 21、Android SDK 35、Gradle 8.9 和 Bash，在原始 TapTap 1.6.2 源码旁运行。优先使用 Git，备用路径需要支持 dry-run 的 GNU patch。脚本会先整组检查，再按各 Kotlin 和 Manifest 文件的换行格式应用。

~~~bash
git clone --depth 1 --branch 1.6.2 https://github.com/KieronQuinn/TapTap.git
cd TapTap-ScreenQA-Patch
TAPTAP_SOURCE=../TapTap python -m unittest discover -s tests -v
bash scripts/apply.sh ../TapTap
bash scripts/build.sh ../TapTap
~~~

测试只在临时目录复制四个相关文件，检查 LF、CRLF、重复应用和冲突保护。源码包若已应用历史补丁，请勿直接叠加当前补丁。构建后在 TapTap 目录下生成 app/build/outputs/apk/release/app-release-unsigned.apk，分发前需与新版 ScreenQA 使用同一可信证书签名，并核实源码对应关系。不要提交私钥。

## 安装

1. 核对现有安装和签名，保留已有配置。签名不兼容时请改用独立测试设备。
2. 在独立测试设备先安装新版 ScreenQA，再安装同签名的配套 TapTap。
3. 打开 TapTap，授予无障碍、悬浮窗、电池无限制。
4. 设置 → 双击动作 → 启动应用 → **ScreenQA**。
5. Android 11–13 需要在 ScreenQA 手动勾选同签名兼容并保存。Android 14 及以上默认共享发送方身份。
6. 确认 TapTap 常驻通知存在，用磁贴对照验证。系统未提供身份时，兼容开关只放行已持有签名级权限的应用。

## 更新与签名

- 不同签名的版本不能互相覆盖。同一构建者需为两个应用使用同一可信签名。
- 不要从应用商店更新 TapTap，会因签名冲突失败或覆盖修改。
- 签名不一致时请先保留现有应用和数据。不要为了试用而卸载已有版本。

## GPL 合规

TapTap 使用 **GPL-3.0**。本仓库的补丁属于衍生作品，同样使用 GPL-3.0。

如果你分发打补丁后的 APK，必须提供**完整的对应源码**。推荐做法：

- 在 Release 中同时提供源码 zip；
- 或提供本补丁 + 明确的上游 tag/commit + 构建说明；
- 保留上游版权声明和 `LICENSE`；
- 不添加额外限制。

详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。

## 安全提示

TapTap 需要无障碍和前台服务权限。请只使用你信任的构建，并自行审查补丁。不要安装来源不明的“修改版 TapTap”。

漏洞报告方式、范围和处理流程见 [SECURITY.md](SECURITY.md)。

## 相关仓库

- [ScreenQA](https://github.com/EEElysia1111/ScreenQA)：截屏识题应用。
