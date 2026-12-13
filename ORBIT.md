# Orbit HD2

Orbit is a Windows desktop fork of [QLongYan's HD2LobbyBrowser V33](https://github.com/QLongYan/HD2LobbyBrowser/tree/235773bae337ae4751f040371de98f2463fbbe16). It uses the original project's Steam public room discovery and mission tables with a new Qt window. It runs independently of Echelon, MDL3 and Chef.

## Start from Steam

1. In your Steam Library, right-click **Helldivers 2** and choose **Manage → Browse local files**. Create a folder named `LobbyBrowser` beside `start_protected_game.exe`.
2. Copy the entire Orbit build (including `_internal`) into `LobbyBrowser`. Keep `OrbitHD2.exe`, `OrbitSteam.exe` and `_internal` together.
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

If Orbit is already running when you press **Play**, it switches to following the game session.

## Start manually

1. Open Steam and launch Helldivers 2 in borderless or windowed mode. Exclusive fullscreen can cover desktop overlays.
2. Start OrbitHD2.exe and keep its adjacent _internal folder in place. If Orbit is already running, the shortcut reopens it.
3. Press F6 to show or hide the window. If another app owns F6, look at the shortcut in the header. Orbit tries Ctrl+Alt+F6 next. You can also use the notification area icon.
4. Choose a public room and double-click it, or select it and press Enter in the list. Orbit asks Steam to join and hides. Check the game for the outcome. Rooms can fill, change or disappear during a scan.

Steam can briefly show Helldivers 2 as running during a search. If you started Orbit first, hide it and let the current search finish before launching the game.

## Controls

| Action | Control |
|---|---|
| Show or hide | F6 or the notification area icon |
| Hide | Esc |
| Refresh | F5 or Ctrl+R |
| Search | Ctrl+F. Type a mission, location, host if known, map type or variant. Enter moves focus to results. |
| Select a room | Arrow keys or click |
| Request join | Enter in the list, double-click, or Join squad |
| Resize or move | Drag the lower-right corner or title bar |
| Remember a setup | Presets offers three slots. Last-used filters save automatically. |
| Change opacity | Presets offers 80%, 88%, 95% or 100% |
| Language | EN, 繁中 or 简中 in the header |
| Exit | X or Quit in the notification area |

## How results work

- The default search samples active planets across the three fronts. For a targeted search, choose one planet. Numbers in that menu count public rooms from the previous multi-planet scan. Steam limits the results of each query.
- Asia first ranks Asian rooms above other regions, then applies your sort order. Choose Asia to hide all other regions. Steam does not report host cities. Hong Kong relay is a separate measurement from your computer. Each region shares an estimated best relay round trip. A dash means there is no measurement.
- Joinable only requires a public room with a mission and space. Turn it off to include other public listings. SOS and Steam-only filtering are independent. The latter excludes crossplay sessions.
- Crossplay host names and platforms are often unavailable through Steam. Orbit omits the separate PlayFab sign-in and shows Crossplay when appropriate. Map types can include several possibilities and variants describe the planet.
- Refresh defaults to 30 seconds after the last search completes, with no overlapping scans. Hiding the window pauses automatic refresh. A search already in progress can finish. Orbit requests a fresh list before joining results older than 100 seconds.
- Orbit starts a short-lived Steam search process. It uses the Steam library in your installation and the upstream community and game war services. Relay measurements use the bundled Steam relay list. It does not inject code into the game, edit Steam launch settings, run an HTTP server or use the upstream updater.
- Settings and cache files are in %LOCALAPPDATA%\OrbitHD2. Room lists stay in memory. Use the --tray argument to start hidden or --demo for offline sample data with joining disabled.

## Build the fork

The Git branch is hino/overlay. The original application and MIT license are under github发布. This fork uses Python 3.12 x64, PySide6 Essentials and PyInstaller. From the repository root in PowerShell, run the following commands.

```powershell
python -m pip install -r requirements-orbit.txt
python orbit.py --demo
python -m unittest discover -s tests
.\build.ps1
```

The executable is in dist\OrbitHD2. Run python tests/preview.py to render examples. The optional python tests/live.py smoke test reads public rooms through the packaged worker and never sends a join request. The inherited upstream release workflow builds the original client. Use build.ps1 for Orbit.

## Credits

Steam discovery and data tables © 2026 QLongYan, MIT license included. The application uses dynamically linked Qt for Python (PySide6 Essentials) with Shiboken, and the Python runtime. See [Qt for Python](https://doc.qt.io/qtforpython-6/) and [Qt sources](https://download.qt.io/official_releases/QtForPython/). This is an unofficial community tool.
