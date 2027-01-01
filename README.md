# Stardust-Neko-Pointers

一套双子星猫娘主题的 Windows 动态鼠标指针，包含伴侣版（`Soft-Companion`）与纯四芒星版（`Pure-Sparkle`）两种风格，浅色 / 深色共 4 套主题，提供 60 帧与 30 帧两个独立版本。一共 32 枚动态 `.ani` 样式，并覆盖常见的系统文件拖拽与资源管理器分栏光标。

## 包含内容

- **两种风格 × 浅深 4 套主题**：`Soft-Companion`（双子星猫娘伴侣版，15 种表情与对应动作细节）与 `Pure-Sparkle`（弧边四芒星版），采用柔和阴影以适配浅色与深色背景。
- **32 枚动态样式 + 系统拖拽/分栏**：
  - **Windows 原生 17 枚**（免管理员直接安装）：`Arrow`, `Help`, `AppStarting`, `Wait`, `Crosshair`, `IBeam`, `NWPen`, `No`, `SizeNS`, `SizeWE`, `SizeNWSE`, `SizeNESW`, `SizeAll`, `UpArrow`, `Hand`, `Pin`, `Person`。
  - **扩展 15 枚**（通过开源 [Windhawk](https://windhawk.net/) 接管）：`PanCenter`, `PanUp`, `PanDown`, `PanLeft`, `PanRight`, `Grab`, `Grabbing`, `ZoomIn`, `ZoomOut`, `Copy`, `Alias`, `ColResize`, `RowResize`, `Cell`, `VerticalText`，用于常见浏览器与桌面软件的抓手、缩放、调列宽、中键滚动，以及文件资源管理器的拖拽（复制/移动/快捷方式/禁止）与分栏光标。
- **60 帧 / 30 帧双版本**：全部采用连续动画 `.ani`，两个帧率独立分包，按需下载。
- **一键中文安装与无损还原**：支持选择主题、指针大小（`32px` / `48px` / `64px`）与安装范围（完整 32 件套 / 仅基础 17 件套）；完整模式会自动隐藏 Windhawk 托盘图标，在后台静默运行。

## 下载与安装

1. 前往 [Releases](https://github.com/faertong123/Stardust-Neko-Pointers/releases/latest) 下载压缩包（推荐 `Stardust-Neko-Pointers-v4.0.0-60fps-All-Themes.zip`，内含全部 4 套主题；低配置设备可选 `30fps-All-Themes`）。
2. 解压后双击 `Install.cmd`（克隆仓库可直接双击 `Install-60fps.cmd` 或 `Install-30fps.cmd`）。
3. 选择主题（`1–4`：`Soft-Companion` 浅/深、`Pure-Sparkle` 浅/深）。
4. 选择指针大小：`[1] 32px`、`[2] 48px`、`[3] 64px`、`[4] 保持当前`。
5. 选择覆盖范围：
   - **`[1] 完整 32 件套`**：17 系统 + 15 扩展（自动通过 `winget` 安装 Windhawk 并编译启用 `windhawk/stardust-neko-extra-cursors.wh.cpp`）。资源管理器拖拽与分栏光标实时生效；安装前已打开的浏览器或桌面软件重开一次生效。
   - **`[2] 仅基础 17 件套`**：无需管理员权限，无第三方依赖。
6. 随时重新运行脚本并选择还原，即可无损恢复系统原来的指针与大小。

## 效果预览

### Soft-Companion（双子星猫娘伴侣版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Soft-Companion-Light](previews/Soft-Companion-Light/Preview.png) | ![Soft-Companion-Dark](previews/Soft-Companion-Dark/Preview.png) |
| ![Soft-Companion-Light Animated](previews/Soft-Companion-Light/Animated-Roles.webp) | ![Soft-Companion-Dark Animated](previews/Soft-Companion-Dark/Animated-Roles.webp) |

### Pure-Sparkle（弧边四芒星版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Pure-Sparkle-Light](previews/Pure-Sparkle-Light/Preview.png) | ![Pure-Sparkle-Dark](previews/Pure-Sparkle-Dark/Preview.png) |
| ![Pure-Sparkle-Light Animated](previews/Pure-Sparkle-Light/Animated-Roles.webp) | ![Pure-Sparkle-Dark Animated](previews/Pure-Sparkle-Dark/Animated-Roles.webp) |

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

## 更新记录

### v4.0.0

- 修复完整 32 件套在部分后台进程中占用过多系统句柄，导致 Chrome 无法启动或任务栏图标变白变空的问题（Windhawk 扩展改为按光标类型按需加载、卸载时正确释放句柄，并跳过无窗口后台子进程）。
- 修复伴侣版拖拽、缩放与调整尺寸指针里，汗滴、爱心、波纹与加号等动态元素来回倒放或在结尾闪烁的问题。
- 提高浅色与深色主题中放大镜、缩小镜 `+` / `-` 符号的对比度，在亮色与暗色背景上都更容易辨认。

### v3.3.0

- 安装菜单新增「检查更新」，会自动下载并应用新版本，保留当前主题、大小和覆盖范围。
- 支持国内 GitHub 镜像回退；检查或下载失败时会给出镜像和夸克网盘地址。

### v3.2.0

修复了 Chrome 中键自动滚动时，圆圈和方向指针没有换成主题样式的问题。

### v3.1.1

修复了部分屏幕上扩展指针比系统指针小的问题。抓手、缩放、中键滚动等指针现在会跟随 Windows 的显示缩放设置。

### v3.1.0

- **Windows OLE 文件拖拽光标（`ole32.dll`）**：接管 `Copy`、`Link`、`Move`、`NoDrop` 及对应滚动拖拽光标，解决从资源管理器拖文件到浏览器或桌面软件时变回系统白箭头的问题。
- **资源管理器与 Win32 分栏 / 滚动（`comctl32.dll`、`explorerframe.dll`）**：接管列宽 / 行高分隔条、拖拽与中键平移光标。
- **按需懒加载（Windhawk Mod `v1.1.0`）**：非 Chromium 进程仅在触发拖拽或分栏光标时才加载资源，未触发时不额外占用内存与 GDI。

## 命令行调用与本地构建

```powershell
# 基础 17 件套（免管理员）
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Install -Theme Soft-Companion-Light -Fps 60 -Size Medium -Mode Basic17

# 完整 32 件套（自动编译启用 Windhawk Mod）
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Install -Theme Soft-Companion-Light -Fps 60 -Size Medium -Mode Full32

# 一键还原
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action Restore

# 检查更新（仅查看）
powershell -ExecutionPolicy Bypass -File .\Install-Cursors.ps1 -Action CheckUpdate -CheckOnly
```

```powershell
# 并行构建全部 4 套主题 × 32 枚动态指针（60fps & 30fps）+ 预览图
python scripts/build_themes.py --theme all --fps all --workers 4

# 运行测试
python -m unittest discover -s tests -v
```

## 致谢与协议

- 本项目源码、渲染引擎、指针资产与脚本：**[MIT License](LICENSE)**
- `windhawk/stardust-neko-extra-cursors.wh.cpp` 基于 MIT 协议的 `chromium-cursor-remap`（mazany）与 [`ai-chan-pixel-cursors`](https://github.com/114514Qwe-hue/ai-chan-pixel-cursors)（114514Qwe-hue）适配，改为直接加载多分辨率 SDF `.ani` 帧。
