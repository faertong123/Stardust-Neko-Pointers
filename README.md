# Stardust-Neko-Pointers

原创紫发异色瞳星尘猫灵（哈基米 / 小Gem）主题高清 Windows 11 Fluent 风格鼠标指针套件。基于程序化 SDF 矢量渲染引擎 + 无白边精绘圆润头像，提供 **浅色 / 深色 × 伴侣 / 纯星芒** 共 **4 套完整 17 角色**现代指针、**60 FPS / 30 FPS 双帧率版本**，以及免管理员中文三级一键安装 / 切帧率 / 切大小 / 无损还原工具。

## v2.0.0 重点升级

- **无白边小Gem头像**：彻底移除旧版白色贴纸外描边，改用柔和 Fluent 方向阴影，在纯白与深黑背景下都自然通透。
- **全套 17 角色现代 Windows 11 Fluent 重制**：全面升级此前仍偏老式质感的辅助角色——`Crosshair` 精准环状准星、`IBeam` 纤细工字梁、`NWPen` 45° 触控笔、`SizeNS / SizeWE / SizeNWSE / SizeNESW / SizeAll` 分离式开放折线箭头、`UpArrow`、`Hand` 流线指手、Windows 11 风格的 `Pin / Person` 指手徽章，以及无厚重白圈的干净双层表面质感。
- **原生 60 FPS + 30 FPS 双帧率**：所有动态 `.ani` 均提供 **60 FPS（`rate = 1` 丝滑高刷）** 与 **30 FPS（`rate = 2` 经典兼容）** 两套动画，共享静态 `.cur`，安装后在「鼠标属性 → 指针」自动注册全部 **8 套方案**。

## 快速下载与安装（普通用户推荐）

前往 [Releases 页面](https://github.com/faertong123/Stardust-Neko-Pointers/releases/latest) 下载：

- **全套合集（推荐）**：`Stardust-Neko-Pointers-v2.0.0-All-Themes.zip`（含全部 4 套主题，且每套均内置 60 FPS 与 30 FPS）
- **单套独立包**：`Stardust-Neko-Pointers-v2.0.0-<主题名>.zip`（内置 60 FPS 与 30 FPS）

安装步骤：
1. 将压缩包**完整解压**到任意目录。
2. 双击根目录下的 `Install.cmd`（纯 ASCII 启动器 + UTF-8 BOM PowerShell 中文菜单，不乱码）。
3. **一级菜单**选择编号 `1–4` 安装任意主题。
4. **二级菜单**选择动画帧率：`[1] 60 FPS 丝滑高刷版（推荐，直接回车默认）`、`[2] 30 FPS 经典兼容版`。
5. **三级菜单**选择指针大小：`[1] 32px 标准`、`[2] 48px 中号（推荐看清小Gem头像）`、`[3] 64px 大号`、`[4] 保持当前大小`。命令行也可直接传入 `-Fps 60|30` 与 `-Size Small|Medium|Large`。
6. 首次安装会自动把原系统指针与原大小快照备份至 `%LOCALAPPDATA%\Stardust-Neko-Pointers\previous-pointers.clixml`。
7. 随时重新双击 `Install.cmd` 选择 `5`（单套包选 `2`）即可一键无损还原（含原指针与原大小），也可在「鼠标属性 → 指针」中切换已注册的 **8 套方案**（4 套主题 × 30/60 FPS）。

## 效果预览

### Soft-Companion（圆润小Gem头像伴侣版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Soft-Companion-Light](themes/Soft-Companion-Light/Preview.png) | ![Soft-Companion-Dark](themes/Soft-Companion-Dark/Preview.png) |

### Pure-Sparkle（纯净弧边 Gemini 四芒星版）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Pure-Sparkle-Light](themes/Pure-Sparkle-Light/Preview.png) | ![Pure-Sparkle-Dark](themes/Pure-Sparkle-Dark/Preview.png) |

### 完整动效展示

#### Soft-Companion（全部 6 个动态角色：`Arrow` / `Help` / `AppStarting` / `Wait` / `Hand` / `No`）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Soft-Companion-Light All Animated Roles](themes/Soft-Companion-Light/Animated-Roles.gif) | ![Soft-Companion-Dark All Animated Roles](themes/Soft-Companion-Dark/Animated-Roles.gif) |

#### Pure-Sparkle（全部 4 个动态角色：`Arrow` / `AppStarting` / `Wait` / `Hand`）

| 浅色（Light） | 深色（Dark） |
| --- | --- |
| ![Pure-Sparkle-Light All Animated Roles](themes/Pure-Sparkle-Light/Animated-Roles.gif) | ![Pure-Sparkle-Dark All Animated Roles](themes/Pure-Sparkle-Dark/Animated-Roles.gif) |

<details>
<summary>展开查看黑白双背景对比动效（Normal-Loop & Loading-Roles）</summary>

| 主题 | 主指针循环 (`Arrow`) | 加载组合 (`AppStarting` & `Wait`) |
| --- | --- | --- |
| Soft-Companion-Light | ![Soft-Companion-Light Normal Loop](themes/Soft-Companion-Light/Normal-Loop.gif) | ![Soft-Companion-Light Loading Roles](themes/Soft-Companion-Light/Loading-Roles.gif) |
| Soft-Companion-Dark | ![Soft-Companion-Dark Normal Loop](themes/Soft-Companion-Dark/Normal-Loop.gif) | ![Soft-Companion-Dark Loading Roles](themes/Soft-Companion-Dark/Loading-Roles.gif) |
| Pure-Sparkle-Light | ![Pure-Sparkle-Light Normal Loop](themes/Pure-Sparkle-Light/Normal-Loop.gif) | ![Pure-Sparkle-Light Loading Roles](themes/Pure-Sparkle-Light/Loading-Roles.gif) |
| Pure-Sparkle-Dark | ![Pure-Sparkle-Dark Normal Loop](themes/Pure-Sparkle-Dark/Normal-Loop.gif) | ![Pure-Sparkle-Dark Loading Roles](themes/Pure-Sparkle-Dark/Loading-Roles.gif) |

</details>

<details>
<summary>展开查看全部 4 套主题的 17 角色总览图（Windows-Roles.png）</summary>

- **Soft-Companion-Light**
  ![Soft-Companion-Light Roles](themes/Soft-Companion-Light/Windows-Roles.png)
- **Soft-Companion-Dark**
  ![Soft-Companion-Dark Roles](themes/Soft-Companion-Dark/Windows-Roles.png)
- **Pure-Sparkle-Light**
  ![Pure-Sparkle-Light Roles](themes/Pure-Sparkle-Light/Windows-Roles.png)
- **Pure-Sparkle-Dark**
  ![Pure-Sparkle-Dark Roles](themes/Pure-Sparkle-Dark/Windows-Roles.png)

</details>

## 4 套主题一览（每套含完整 17 个 Windows 角色 · 30 & 60 FPS）

| 主题目录 | 配色与表面 | 伴侣形态 | 动态角色 (`.ani`，含 30 / 60 FPS) | 静态角色 (`.cur`) |
| --- | --- | --- | --- | --- |
| `themes/Soft-Companion-Light` | Fluent 瓷白浅色 + 深紫细边 + 柔影 | 无白边圆润小Gem头像（正常/眨眼/哈气） | 6 个：`Arrow`, `Help`, `AppStarting`, `Wait`, `No`, `Hand` | 11 个（现代 Fluent 精准/缩放/笔/定位/人物） |
| `themes/Soft-Companion-Dark` | Fluent 深空紫黑 + 珠光细边 + 柔影 | 无白边圆润小Gem头像（正常/眨眼/哈气） | 6 个：`Arrow`, `Help`, `AppStarting`, `Wait`, `No`, `Hand` | 11 个 |
| `themes/Pure-Sparkle-Light` | Fluent 瓷白浅色 + 深紫细边 + 柔影 | 纯净弧边 Gemini 四芒星 + 暖金伴星 | 4 个：`Arrow`, `AppStarting`, `Wait`, `Hand` | 13 个 |
| `themes/Pure-Sparkle-Dark` | Fluent 深空紫黑 + 珠光细边 + 柔影 | 纯净弧边 Gemini 四芒星 + 暖金伴星 | 4 个：`Arrow`, `AppStarting`, `Wait`, `Hand` | 13 个 |

## 动效与高清封装原则

- **主指针 `Arrow`**：箭头本体 100% 稳重不动。`Soft-Companion` 每隔约 1.5s 轻柔眨眼 + 轻微弹簧呼吸；`Pure-Sparkle` 只有右侧伴星柔和呼吸微光与轻转。
- **反馈与等待态 (`AppStarting` / `Wait` / `Hand` / `Help` / `No`)**：提供 **60 FPS（`rate = 1`）** 与 **30 FPS（`rate = 2`）** 两种流畅度，呈现弧边 Gemini 星芒流光拖尾、星环旋涡、链接轻跳/微闪烁、好奇歪头与可爱小哈气。
- **精密操作态 (`Crosshair` / `IBeam` / `Size*` / `NWPen` / `Pin` / `Person` / `UpArrow`)**：保持高清静态，避免写代码、选文本、拖窗口时分心抖动。
- **轻量化封装**：`Motions/`（30 FPS）与 `Motions-60fps/`（60 FPS）共享 `Shapes/*.cur` 与 `Normal-Still.cur`；所有 `.ani` 使用 RIFF `ACON` 的 `seq + rate` 静止帧复用；静态 `.cur` 内嵌 `32 / 48 / 64 / 96 / 128 px`（`.ani` 内嵌 `32 / 48 / 64 / 96 px`）。

## 本地重新构建与测试

```powershell
# 构建全部 4 套主题（同时生成 30 FPS & 60 FPS）
python scripts/build_themes.py

# 也可只构建指定帧率或主题，例如：
# python scripts/build_themes.py --theme Soft-Companion-Light --fps 60

# 运行完整二进制 / Win32 / 对比度 / 安装器测试
python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
