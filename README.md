# Steam Compatibility Checker (Millennium v3 Plugin)

Checks locally whether your PC or Mac (**Linux / SteamOS, Windows, macOS**) can run any Steam game — **hardware + OS/ProtonDB compatibility** — right on the Steam store page, directly below the video and screenshots carousel.

![Steam Compatibility Checker inside Steam Desktop](assets/screenshot-steam-desktop.jpg)

## Features
- **Color-coded verdicts** with dual **`Min` / `Rec`** badges on the banner header and each component row (**CPU, GPU, RAM, free storage**):
  - **Green**: `Recommended` (`Min: ✓` `Rec: ✓`)
  - **Orange**: `Minimum / Tweaks` (`Min: ✓` `Rec: ✕`)
  - **Red**: `Insufficient / Incompatible` (`Min: ✕`)
- **100% local hardware comparison** — zero PC specs leave your machine. Only public read-only game metadata is fetched (`store.steampowered.com` & `www.protondb.com`).
- **Native Millennium v3 Lua backend** (`backend/main.lua` + `backend/cli_json.py` + `py_modules/`).
- **CSP-safe webkit overlay** (`.millennium/Dist/webkit.js`, pure DOM `createElement`/`textContent` — no `innerHTML` or `eval`).
- **Bilingual EN / FR** auto-detected from Steam page / system locale.
- **Cross-platform**: Linux (tested live), Windows, macOS (Intel & Apple Silicon M1–M4).

## Main Repository & Feedback
- Full source, Decky Loader plugin, companion app, CLI, and unit tests: https://github.com/MatthiasMaj/steam-compatibility-checker
- Bug reports & Windows/macOS testing feedback: https://github.com/MatthiasMaj/steam-compatibility-checker/issues

## Build
```bash
npm run build
```
Generates `.millennium/Dist/webkit.js`.

## License
MIT — independent community project, not affiliated with Valve Corporation, Steam, or ProtonDB.
