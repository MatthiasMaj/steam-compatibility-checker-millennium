"""Client Steam Store API + parseur de configuration requise + ProtonDB API."""

from __future__ import annotations

import html
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

try:
    import ssl  # type: ignore
except ImportError:
    ssl = None  # type: ignore

from .i18n import normalize_lang, steam_api_language

USER_AGENT = "SteamCompatibilityChecker/1.0 (Linux; SteamOS)"
CACHE_TTL_SECONDS = 3600

_cache: dict[str, tuple[float, Any]] = {}


def _get_json(url: str, timeout: int = 8) -> Optional[dict[str, Any]]:
    if ssl is not None:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        ctx = None
        ca_path = "/etc/ssl/certs/ca-certificates.crt"
        try:
            import os

            if os.path.exists(ca_path):
                ctx = ssl.create_default_context(cafile=ca_path)
        except Exception:
            ctx = None

        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                if resp.status != 200:
                    return None
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError):
            pass

    # Fallback via curl (hôte ou conteneur SteamRT)
    for curl_bin in ("curl", "/usr/bin/curl", "/run/host/usr/bin/curl"):
        try:
            res = subprocess.run(
                [curl_bin, "-fsSL", "-m", str(timeout), "-A", USER_AGENT, url],
                capture_output=True,
                text=True,
                timeout=timeout + 2,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return json.loads(res.stdout)
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            continue
    return None


def _strip_tags(raw_html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"</li>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def _extract_gb(text: str) -> Optional[float]:
    if not text:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(TB|To|GB|Go|MB|Mo)\b", text, flags=re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1).replace(",", "."))
    unit = m.group(2).lower()
    if unit in ("tb", "to"):
        return round(val * 1024.0, 1)
    if unit in ("mb", "mo"):
        return round(val / 1024.0, 2)
    return round(val, 1)


def parse_requirements_html(req_html: str) -> dict[str, Any]:
    """Parse le bloc HTML 'pc_requirements' de l'API Steam (FR ou EN)."""
    result: dict[str, Any] = {
        "os": None,
        "cpu": None,
        "ram_gb": None,
        "ram_raw": None,
        "gpu": None,
        "storage_gb": None,
        "storage_raw": None,
        "directx": None,
    }
    if not req_html:
        return result

    text = _strip_tags(req_html)
    for raw_line in text.splitlines():
        line = raw_line.strip(" \t•-*")
        if ":" not in line:
            continue
        label, value = [p.strip() for p in line.split(":", 1)]
        low_label = label.lower()
        if not value:
            continue

        if any(k in low_label for k in ("os", "système d'exploitation", "system")):
            result["os"] = value
        elif any(k in low_label for k in ("processor", "processeur", "cpu")):
            result["cpu"] = value
        elif any(k in low_label for k in ("memory", "mémoire", "ram")):
            result["ram_raw"] = value
            result["ram_gb"] = _extract_gb(value)
        elif any(k in low_label for k in ("graphics", "graphiques", "carte graphique", "gpu", "video")):
            result["gpu"] = value
        elif any(
            k in low_label
            for k in ("storage", "espace disque", "stockage", "disque dur", "hard drive", "disk")
        ):
            result["storage_raw"] = value
            result["storage_gb"] = _extract_gb(value)
        elif "directx" in low_label:
            result["directx"] = value

    return result


def fetch_protondb_summary(appid: int) -> dict[str, Any]:
    """Récupère le résumé ProtonDB pour un AppID Steam."""
    cache_key = f"protondb:{appid}"
    now = time.time()
    if cache_key in _cache and now - _cache[cache_key][0] < CACHE_TTL_SECONDS:
        return _cache[cache_key][1]

    url = f"https://www.protondb.com/api/v1/reports/summaries/{appid}.json"
    data = _get_json(url, timeout=6)
    if not data:
        summary = {
            "available": False,
            "tier": "unknown",
            "best_tier": None,
            "confidence": None,
            "score": None,
            "total_reports": 0,
            "url": f"https://www.protondb.com/app/{appid}",
        }
    else:
        summary = {
            "available": True,
            "tier": str(data.get("tier", "unknown")).lower(),
            "best_tier": str(data.get("bestReportedTier", "")).lower() or None,
            "confidence": data.get("confidence"),
            "score": data.get("score"),
            "total_reports": int(data.get("total", 0) or 0),
            "url": f"https://www.protondb.com/app/{appid}",
        }

    _cache[cache_key] = (now, summary)
    return summary


def fetch_steam_app(
    appid: int,
    force_refresh: bool = False,
    lang: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """Récupère les métadonnées Steam + configs min/rec + statut natif Linux."""
    norm_lang = normalize_lang(lang)
    api_lang = steam_api_language(norm_lang)
    cache_key = f"steam:{appid}:{norm_lang}"
    now = time.time()
    if not force_refresh and cache_key in _cache and now - _cache[cache_key][0] < CACHE_TTL_SECONDS:
        return _cache[cache_key][1]

    url = f"https://store.steampowered.com/api/appdetails?appids={appid}&l={api_lang}"
    payload = _get_json(url, timeout=8)
    if not payload or str(appid) not in payload:
        return None

    entry = payload[str(appid)]
    if not entry.get("success") or "data" not in entry:
        return None

    data = entry["data"]
    pc_req = data.get("pc_requirements") or {}
    if isinstance(pc_req, list):
        pc_req = {}
    linux_req = data.get("linux_requirements") or {}
    if isinstance(linux_req, list):
        linux_req = {}
    mac_req = data.get("mac_requirements") or {}
    if isinstance(mac_req, list):
        mac_req = {}

    platforms = data.get("platforms") or {}
    native_windows = bool(platforms.get("windows"))
    native_mac = bool(platforms.get("mac"))
    native_linux = bool(platforms.get("linux"))

    # Privilégie les specs de l'OS courant si disponibles
    import sys

    if sys.platform == "darwin" and native_mac and mac_req.get("minimum"):
        chosen_req = mac_req
    elif sys.platform.startswith("linux") and native_linux and linux_req.get("minimum"):
        chosen_req = linux_req
    else:
        chosen_req = pc_req

    app_info = {
        "appid": appid,
        "name": data.get("name", f"App {appid}"),
        "header_image": data.get("header_image"),
        "type": data.get("type", "game"),
        "native_windows": native_windows,
        "native_mac": native_mac,
        "native_linux": native_linux,
        "minimum": parse_requirements_html(chosen_req.get("minimum", "")),
        "recommended": parse_requirements_html(chosen_req.get("recommended", "")),
    }
    _cache[cache_key] = (now, app_info)
    return app_info


def search_steam_games(query: str, limit: int = 8, lang: Optional[str] = None) -> list[dict[str, Any]]:
    """Recherche rapide de jeux Steam par nom via l'API publique storesearch."""
    q = query.strip()
    if not q:
        return []
    api_lang = steam_api_language(lang)
    cc = "FR" if api_lang == "french" else "US"
    encoded = urllib.parse.quote(q)
    url = f"https://store.steampowered.com/api/storesearch/?term={encoded}&l={api_lang}&cc={cc}"
    payload = _get_json(url, timeout=6)
    if not payload or "items" not in payload:
        return []

    results: list[dict[str, Any]] = []
    for item in payload["items"][:limit]:
        results.append(
            {
                "appid": int(item.get("id", 0)),
                "name": item.get("name", ""),
                "tiny_image": item.get("tiny_image"),
            }
        )
    return results
