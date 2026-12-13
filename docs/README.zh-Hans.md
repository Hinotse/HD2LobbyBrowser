# Orbit HD2

[English](../README.md) · [繁體中文](README.zh-Hant.md) · **简体中文**

在 Windows 上玩《绝地潜兵 2》时，按 **F6** 就能查看公开房间。先按任务、星球、阵营或难度筛选，再双击房间，通过 Steam 加入小队。Orbit 在独立的置顶窗口中运行，无需安装模组加载器。

[构建 Orbit](#构建-orbit) · [设置 Steam 启动选项](#设置-steam-启动选项) · [快捷键](#快捷键)

![Orbit 简体中文界面，显示任务、难度、小队人数、SOS 和中继延迟](images/orbit-zh-Hans.png)

*画面使用离线示例数据。预览模式下无法加入房间。*

## 构建 Orbit

[下载源码 ZIP](https://github.com/Hinotse/HD2LobbyBrowser/archive/refs/heads/hino/overlay.zip) 并解压。已有完整程序的玩家可直接前往[设置 Steam 启动选项](#设置-steam-启动选项)。

请使用 **64 位 Python 3.12** 和 **PowerShell 7**。在包含 `build.ps1` 的文件夹中打开 PowerShell，执行以下命令。构建 Steam 启动程序时会用到 Windows 的 .NET Framework 4 C# 编译器。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-orbit.txt
.\build.ps1
```

构建完成后，程序位于 `dist\OrbitHD2`。想离线试用，可运行 `.\dist\OrbitHD2\OrbitHD2.exe --demo`。

## 设置 Steam 启动选项

1. 在 Steam 库中右键点击《绝地潜兵 2》，选择 **管理 → 浏览本地文件**。在 `start_protected_game.exe` 所在的文件夹中新建 `LobbyBrowser`。
2. 将 `dist\OrbitHD2` **里面的所有文件和文件夹**复制到 `LobbyBrowser`。确认 `OrbitSteam.exe`、`OrbitHD2.exe` 和 `_internal` 位于同一层。
3. 在文件资源管理器中按住 **Shift**，右键点击 **OrbitSteam.exe**，选择 **复制为路径**。
4. 回到 Steam 库，右键点击游戏，打开 **属性 → 通用 → 启动选项**。如果已有启动选项，请先保存原来的内容。
5. 粘贴刚才复制的路径，在末尾加上一个空格和 `%command%`。整行格式如下。

```text
"<Helldivers 2 folder>\LobbyBrowser\OrbitSteam.exe" %command%
```

`<Helldivers 2 folder>` 代表你电脑上的游戏安装文件夹。完整路径只需用一对英文双引号括起来，`%command%` 要保留原样并放在引号外。

关闭设置并点击 **开始游戏**。Orbit 会在系统托盘启动，按 **F6** 即可显示。请将游戏设为无边框或窗口模式。关闭游戏约三秒后，Orbit 会自动退出。如果三分钟内游戏仍未启动，Orbit 也会退出。

**停用自动启动**时，请先恢复原来的启动选项。如果原来是空白，清空该字段即可。然后再移动或删除 `LobbyBrowser` 文件夹。

**手动启动**时，先从 Steam 打开游戏，再运行 `OrbitHD2.exe`。用完后可从系统托盘菜单退出。

## 快捷键

| 操作 | 按键 |
| --- | --- |
| 显示或隐藏窗口 | **F6** 或系统托盘图标。如果 F6 已被占用，可试 **Ctrl+Alt+F6** |
| 搜索 | **Ctrl+F**，输入后按 **Enter** 移到结果列表 |
| 选择房间 | **↑** 或 **↓** |
| 加入小队 | 在列表中按 **Enter**、双击房间，或点击 **加入小队** |
| 刷新 | **F5** 或 **Ctrl+R** |
| 隐藏窗口 | **Esc** |

## 寻找小队

- 想支援难度 9 或 10 的求救任务，可同时选择 **9**、**10**，勾选 **仅 SOS 求救** 和 **仅可加入的房间**。可将这组条件存入三个预设栏位之一。
- **亚洲优先** 会把亚洲房间排在前面。如果只想看亚洲房间，请选 **亚洲**。中继延迟是到区域 Steam 中继站的估算值，香港中继则单独测量。两者都无法反映到房主的实际延迟。
- **活跃星球** 会抽查多个星球。想集中搜索某个星球，可直接选择该星球。房间可能在加入前满员或更换任务。
- 默认每次搜索完成后等待 30 秒再刷新。隐藏窗口时会暂停自动刷新。

Orbit 沿用 [QLongYan 的 HD2LobbyBrowser V33](https://github.com/QLongYan/HD2LobbyBrowser/tree/235773bae337ae4751f040371de98f2463fbbe16) 的 Steam 房间搜索程序和任务数据，采用 [MIT 许可证](../LICENSE)。
