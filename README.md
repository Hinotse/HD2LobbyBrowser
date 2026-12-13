# Orbit HD2

**English** · [繁體中文](docs/README.zh-Hant.md) · [简体中文](docs/README.zh-Hans.md)

Browse public **Helldivers 2** squads on Windows before you join. Press **F6** over the game, filter by mission, planet, faction or difficulty, then double-click a room to ask Steam to join. Orbit runs in a separate window and requires no mod loader.

[Build Orbit](#build-orbit) · [Steam launch command](#steam-launch-command) · [Controls](#controls) · [Full guide](ORBIT.md)

![Orbit showing sample missions, open squad slots, SOS calls and regional relay times](docs/images/orbit-en.png)

*Offline preview with sample rooms. Joining is disabled in preview mode.*

## Build Orbit

[Download the source ZIP](https://github.com/Hinotse/HD2LobbyBrowser/archive/refs/heads/hino/overlay.zip) and extract it. The ZIP contains source code. If you already have a built copy, skip to [Steam launch command](#steam-launch-command).

Use **64-bit Python 3.12** and **PowerShell 7** on Windows. Open PowerShell in the folder containing `build.ps1`. The Steam launcher build uses the Windows .NET Framework 4 C# compiler.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-orbit.txt
.\build.ps1
```

The complete app is in `dist\OrbitHD2`. Keep both executables and the `_internal` folder together. To try the interface offline, run `.\dist\OrbitHD2\OrbitHD2.exe --demo`.

## Steam launch command

1. In your Steam Library, right-click **Helldivers 2** and choose **Manage → Browse local files**. Create a folder named `LobbyBrowser` beside `start_protected_game.exe`.
2. Copy the **contents** of `dist\OrbitHD2` into `LobbyBrowser`. Keep `OrbitHD2.exe`, `OrbitSteam.exe` and `_internal` together.
3. In File Explorer, hold **Shift** and right-click **OrbitSteam.exe**. Choose **Copy as path**.
4. In Steam, right-click **Helldivers 2** and open **Properties → General → Launch Options**. Save any existing text so you can restore it later.
5. Paste the copied path into the field, then add one space and `%command%`. The whole line should follow this pattern.

```text
"<Helldivers 2 folder>\LobbyBrowser\OrbitSteam.exe" %command%
```

**`<Helldivers 2 folder>` is a placeholder.** Use your own full path with one pair of double quotes around it. Leave `%command%` exactly as written, outside the quotes.

Close **Properties** and click **Play**. Steam replaces `%command%` with the normal game launch command. `OrbitSteam.exe` starts the game and opens Orbit in the system tray. Press **F6** to browse. Use **borderless** or **windowed** mode so the overlay stays visible.

Orbit exits about three seconds after the game closes. If the game never starts, Orbit exits after three minutes.

**To undo**, restore your previous launch options, or clear the field if it was empty. Do this before moving or removing the folder.

**Manual launch** also works. Start the game first, then open `OrbitHD2.exe`. Use the tray menu to quit when you're done.

## Controls

| Action | Shortcut |
| --- | --- |
| Show or hide Orbit | **F6** or the tray icon. If F6 is taken, try **Ctrl+Alt+F6**. |
| Search | **Ctrl+F**, then **Enter** to focus the results |
| Choose a room | **↑** or **↓** |
| Request to join | **Enter** in the list, double-click, or **Join squad** |
| Refresh | **F5** or **Ctrl+R** |
| Hide without quitting | **Esc** |

## Find a squad

- For a difficulty 9 or 10 rescue, select **9** and **10**, enable **SOS only** and **Joinable only**, then save the combination in **Presets**. There are three slots.
- **Asia first** keeps other regions in the list. Choose **Asia** to filter them out. **Relay** estimates the trip to a regional Steam relay. The Hong Kong reading is a separate reference. Neither measures the connection to the host.
- **Active planets** samples several planets. Select a specific planet for a targeted search. Rooms can fill or change before Steam completes a join.
- Results refresh every 30 seconds by default while Orbit is visible. Hiding the window pauses automatic refresh.

Orbit is an unofficial fork of [QLongYan’s HD2LobbyBrowser V33](https://github.com/QLongYan/HD2LobbyBrowser/tree/235773bae337ae4751f040371de98f2463fbbe16). It reuses the Steam discovery code and mission tables under the [MIT license](LICENSE).
