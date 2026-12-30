#!/usr/bin/env python3
"""Pont JSON CLI appelé par le backend Lua Millennium v3."""

from __future__ import annotations

import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(BACKEND_DIR)
REPO_ROOT = os.path.dirname(PLUGIN_ROOT)

for candidate in (PLUGIN_ROOT, REPO_ROOT):
    if os.path.isdir(os.path.join(candidate, "py_modules")) and candidate not in sys.path:
        sys.path.insert(0, candidate)

from py_modules.comparator import compare_compatibility
from py_modules.hardware import detect_hardware
from py_modules.i18n import normalize_lang, t
from py_modules.steam_api import fetch_protondb_summary, fetch_steam_app, search_steam_games


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing command."}, ensure_ascii=False))
        return 1

    cmd = sys.argv[1]
    if cmd == "get_hardware":
        print(json.dumps(detect_hardware(), ensure_ascii=False))
        return 0

    if cmd == "check_game":
        raw_appid = sys.argv[2] if len(sys.argv) > 2 else ""
        lang = normalize_lang(sys.argv[3] if len(sys.argv) > 3 else None)
        try:
            appid = int(raw_appid)
        except ValueError:
            print(json.dumps({"error": t("err_invalid_appid", lang)}, ensure_ascii=False))
            return 0
        hw = detect_hardware()
        app_info = fetch_steam_app(appid, lang=lang)
        if not app_info:
            print(
                json.dumps(
                    {"error": t("err_fetch_steam", lang, appid=appid)},
                    ensure_ascii=False,
                )
            )
            return 0
        protondb = fetch_protondb_summary(appid)
        report = compare_compatibility(hw, app_info, protondb, lang=lang)
        report["hardware"] = {
            "cpu": hw["cpu"]["name"],
            "gpu": hw["gpu"]["name"],
            "ram_gb": hw["ram_gb"],
            "free_gb": hw["storage"]["free_gb"],
            "form_factor": hw["form_factor"],
        }
        print(json.dumps(report, ensure_ascii=False))
        return 0

    if cmd == "search_games":
        query = sys.argv[2] if len(sys.argv) > 2 else ""
        lang = normalize_lang(sys.argv[3] if len(sys.argv) > 3 else None)
        print(json.dumps(search_steam_games(query, lang=lang), ensure_ascii=False))
        return 0

    print(json.dumps({"error": f"Unknown command: {cmd}"}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
