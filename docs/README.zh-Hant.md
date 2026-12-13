# Orbit HD2

[English](../README.md) · **繁體中文** · [简体中文](README.zh-Hans.md)

在 Windows 上玩《絕地戰兵 2》時，按 **F6** 就能查看公開房間。先按任務、星球、陣營或難度篩選，再按兩下房間，透過 Steam 加入小隊。Orbit 是獨立運作的置頂視窗，無須安裝模組載入器。

[建置 Orbit](#建置-orbit) · [設定 Steam 啟動選項](#設定-steam-啟動選項) · [快捷鍵](#快捷鍵)

![Orbit 繁體中文介面，顯示任務、難度、小隊人數、SOS 及中繼延遲](images/orbit-zh-Hant.png)

*畫面使用離線範例資料。預覽模式下無法加入房間。*

## 建置 Orbit

[下載原始碼 ZIP](https://github.com/Hinotse/HD2LobbyBrowser/archive/refs/heads/hino/overlay.zip) 並解壓縮。已有完整程式的玩家可直接前往[設定 Steam 啟動選項](#設定-steam-啟動選項)。

請使用 **64 位元 Python 3.12** 和 **PowerShell 7**。在包含 `build.ps1` 的資料夾開啟 PowerShell，執行以下指令。建置 Steam 啟動程式時會用到 Windows 的 .NET Framework 4 C# 編譯器。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-orbit.txt
.\build.ps1
```

建置完成後，程式位於 `dist\OrbitHD2`。想離線試用，可執行 `.\dist\OrbitHD2\OrbitHD2.exe --demo`。

## 設定 Steam 啟動選項

1. 在 Steam 收藏庫中，以滑鼠右鍵按一下《絕地戰兵 2》，選擇 **管理 → 瀏覽本機檔案**。在 `start_protected_game.exe` 所在的資料夾建立 `LobbyBrowser`。
2. 將 `dist\OrbitHD2` **裡面的所有檔案和資料夾**複製到 `LobbyBrowser`。確認 `OrbitSteam.exe`、`OrbitHD2.exe` 和 `_internal` 位於同一層。
3. 在檔案總管中按住 **Shift**，以滑鼠右鍵按一下 **OrbitSteam.exe**，選擇 **複製為路徑**。
4. 回到 Steam 收藏庫，以滑鼠右鍵按一下遊戲，開啟 **內容 → 一般 → 啟動選項**。如有原本的設定，請先記下來。
5. 貼上剛才複製的路徑，在結尾加上一個空格和 `%command%`。整行格式如下。

```text
"<Helldivers 2 folder>\LobbyBrowser\OrbitSteam.exe" %command%
```

`<Helldivers 2 folder>` 代表你電腦上的遊戲安裝資料夾。完整路徑只需用一對英文雙引號括起來，`%command%` 要保留原樣並放在引號外。

關閉設定並按 **開始遊戲**。Orbit 會在系統匣啟動，按 **F6** 即可顯示。遊戲請使用無邊框或視窗模式。關閉遊戲約三秒後，Orbit 會自動退出。如果三分鐘內遊戲仍未啟動，Orbit 也會退出。

**停用自動啟動**時，請先還原原本的啟動選項。若原本為空白，清空欄位即可。完成後才移動或刪除 `LobbyBrowser` 資料夾。

**手動啟動**時，先從 Steam 開啟遊戲，再執行 `OrbitHD2.exe`。用完後可從系統匣選單退出。

## 快捷鍵

| 操作 | 按鍵 |
| --- | --- |
| 顯示或隱藏視窗 | **F6** 或系統匣圖示。若 F6 已被佔用，可試 **Ctrl+Alt+F6** |
| 搜尋 | **Ctrl+F**，輸入後按 **Enter** 移到結果清單 |
| 選擇房間 | **↑** 或 **↓** |
| 加入小隊 | 在清單按 **Enter**、按兩下房間，或按 **加入小隊** |
| 重新整理 | **F5** 或 **Ctrl+R** |
| 隱藏視窗 | **Esc** |

## 尋找小隊

- 想支援難度 9 或 10 的求救任務，可同時選取 **9**、**10**，勾選 **僅 SOS 求救** 和 **僅可加入的房間**。可將這組條件存入三個預設欄位之一。
- **亞洲優先** 會把亞洲房間排在前面。若只想看亞洲房間，請選 **亞洲**。中繼延遲是到區域 Steam 中繼站的估算值，香港中繼則另行量度。兩者都無法反映到房主的實際延遲。
- **活躍星球** 會抽查多個星球。想集中搜尋某個星球，可直接選取該星球。房間可能在加入前額滿或更換任務。
- 預設每次搜尋完成後等候 30 秒再更新。隱藏視窗時會暫停自動更新。

Orbit 沿用 [QLongYan 的 HD2LobbyBrowser V33](https://github.com/QLongYan/HD2LobbyBrowser/tree/235773bae337ae4751f040371de98f2463fbbe16) 的 Steam 房間搜尋程式和任務資料，採用 [MIT 授權條款](../LICENSE)。
