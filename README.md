# Stardust-Neko-Pointers

原创紫发异色瞳星尘猫灵（哈基米 / 小Gem）主题高清 Windows 11 Fluent 风格鼠标指针套件。基于程序化 SDF 矢量渲染引擎 + 无白边精绘圆润头像，**v3.1.0 全面接管系统原生 17 枚 + 浏览器/Electron 扩展 15 枚 + Windows OLE 文件拖拽与资源管理器分栏光标**，主力推荐 **60 FPS 高刷版**（另附轻量 30 FPS 版），支持一键安装、切大小、双模式（基础 17 件 / 完整 32 件）与无损还原。

## v3.1.0 更新亮点

- **Windows OLE 文件拖拽光标全面接管（`ole32.dll`）**：接管 `Copy`（复制）、`Link`（快捷方式）、`Move`（移动）、`NoDrop`（禁止）以及对应滚动拖拽光标，修复从文件资源管理器拖拽文件到浏览器 / 桌面软件时回退成系统白箭头 + `+` 虚线框的问题。
- **文件资源管理器与 Win32 分栏/中键滚动接管（`comctl32.dll` & `explorerframe.dll`）**：接管列宽 / 行高分栏分隔条、拖拽与中键平移光标，全桌面体验更加统一。
- **零 GDI 按需懒加载**：非 Chromium 桌面进程采用按需懒加载策略，未触发拖拽 / 分栏光标时零 `.ani` 内存与零 GDI 渲染开销；Windhawk Mod 升级至 `v1.1.0`（重新运行 `Install.cmd` 自动重新编译并平滑热重载）。

## v3.0.0 重点升级

- **32 枚全角色覆盖（告别浏览器/Electron 原生白图标）**：
  - **Windows 原生 17 枚**（免管理员直装）：`Arrow`, `Help`, `AppStarting`, `Wait`, `Crosshair`, `IBeam`, `NWPen`, `No`, `SizeNS`, `SizeWE`, `SizeNWSE`, `SizeNESW`, `SizeAll`, `UpArrow`, `Hand`, `Pin`, `Person`。
  - **Windhawk 扩展 15 枚**（接管 Chrome / Edge / VS Code / Antigravity 等 Chromium/Electron 应用硬编码光标）：`PanCenter`, `PanUp`, `PanDown`, `PanLeft`, `PanRight`, `Grab`, `Grabbing`, `ZoomIn`, `ZoomOut`, `Copy`, `Alias`, `ColResize`, `RowResize`, `Cell`, `VerticalText`。
- **零晃头 + 15 套无缝表情 + 专属道具动效**：`Soft-Companion` 小Gem 头像锁定静止不晃，针对不同角色切换 15 种无缝表情并叠加 60 FPS 专属道具（`Grab`/`Grabbing` 软萌猫爪、`Size*`/`ColResize`/`RowResize` 滑落汗滴、`Person` 飘浮粉红爱心、`IBeam`/`VerticalText` 圆框眼镜扫光、`Pin` 雷达波纹、`Copy` 翠绿 `+` 残影、`Pan*` 三条速度风线）；`Pure-Sparkle` 为稳态四芒星核心 + 丝滑星光波纹。
- **32 枚全部升级为连续丝滑动态 `.ani`**：彻底移除旧版「一顿一顿」的长时间静止冻结帧，统一采用均匀步长（60 FPS = 1 jiffy/步）的 C² 连续余弦呼吸、轨道旋转与微动效。
- **无托盘静默运行 Windhawk**：安装器自动隐藏 Windhawk 托盘图标（`HideTrayIcon=1`）并自动补齐 `.whl` 运行时依赖；已打开的浏览器 / Antigravity / Electron 应用重开一次即可接管全部 15 个扩展光标。
- **双模式中文一键安装器**：支持 `[1] 完整 32 件套（自动配置开源 Windhawk + MIT Mod）` 与 `[2] 仅基础 17 件套（免管理员、零依赖）`。
- **无白边小Gem头像**：柔和 Fluent 方向阴影，在纯白与深黑背景下都自然通透。

## 快速安装

1. 双击 `Install-60fps.cmd`（或压缩包内的 `Install.cmd`；另附 `Install-30fps.cmd`）。
2. 选择主题（`1–4`：`Soft-Companion` 浅/深、`Pure-Sparkle` 浅/深）。
3. 选择指针大小：`[1] 32px`、`[2] 48px`、`[3] 64px`、`[4] 保持当前`。
4. 选择覆盖范围：
   - **`[1] 完整 32 件套`**：17 系统 + 15 扩展（自动通过 `winget` 安装开源 [Windhawk](https://windhawk.net/) 并编译启用 `windhawk/stardust-neko-extra-cursors.wh.cpp`）。
   - **`[2] 仅基础 17 件套`**：无需管理员权限，无第三方依赖。
5. 随时重新运行并选择还原即可无损恢复系统原指针与原大小。

## 命令行快速调用

```powershell
# 基础 17 件套（免管理员）
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Install -Theme Soft-Companion-Light -Fps 60 -Size Medium -Mode Basic17

# 完整 32 件套（自动编译启用 Windhawk Mod，接管浏览器/Electron 光标）
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Install -Theme Soft-Companion-Light -Fps 60 -Size Medium -Mode Full32

# 一键还原
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Restore
```

## 效果预览

### Soft-Companion（圆润小Gem头像伴侣版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Soft-Companion-Light](previews/Soft-Companion-Light/Preview.png) | ![Soft-Companion-Dark](previews/Soft-Companion-Dark/Preview.png) |
| ![Soft-Companion-Light Animated](previews/Soft-Companion-Light/Animated-Roles.gif) | ![Soft-Companion-Dark Animated](previews/Soft-Companion-Dark/Animated-Roles.gif) |

### Pure-Sparkle（纯净弧边 Gemini 四芒星版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Pure-Sparkle-Light](previews/Pure-Sparkle-Light/Preview.png) | ![Pure-Sparkle-Dark](previews/Pure-Sparkle-Dark/Preview.png) |
| ![Pure-Sparkle-Light Animated](previews/Pure-Sparkle-Light/Animated-Roles.gif) | ![Pure-Sparkle-Dark Animated](previews/Pure-Sparkle-Dark/Animated-Roles.gif) |

<details>
<summary>展开查看全部 4 套主题的 32 角色总览图（Windows-Roles.png）</summary>

- **Soft-Companion-Light**
  ![Soft-Companion-Light Roles](previews/Soft-Companion-Light/Windows-Roles.png)
- **Soft-Companion-Dark**
  ![Soft-Companion-Dark Roles](previews/Soft-Companion-Dark/Windows-Roles.png)
- **Pure-Sparkle-Light**
  ![Pure-Sparkle-Light Roles](previews/Pure-Sparkle-Light/Windows-Roles.png)
- **Pure-Sparkle-Dark**
  ![Pure-Sparkle-Dark Roles](previews/Pure-Sparkle-Dark/Windows-Roles.png)

</details>

## 本地构建与测试

```powershell
# 并行构建全部 4 套主题 × 32 枚全动态（60fps & 30fps）+ 预览图
python scripts/build_themes.py --theme all --fps all --workers 4

# 运行完整二进制 / Win32 / 防卡顿 / 对比度 / 安装器测试
python -m unittest discover -s tests -v
```

## 致谢与 License

- 本项目源码、渲染引擎、指针资产与脚本：**[MIT License](LICENSE)**
- `windhawk/stardust-neko-extra-cursors.wh.cpp` 基于 MIT 协议的 `chromium-cursor-remap`（mazany）与 [`ai-chan-pixel-cursors`](https://github.com/114514Qwe-hue/ai-chan-pixel-cursors)（114514Qwe-hue）适配，改为直接加载 Stardust Neko 多分辨率 SDF `.ani` 帧（无需像素最近邻放大）。
