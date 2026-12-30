"""Internationalisation légère (FR / EN) sans dépendance externe."""

from __future__ import annotations

import os
from typing import Optional

SUPPORTED_LANGS = ("fr", "en")


def normalize_lang(lang: Optional[str] = None) -> str:
    """Retourne 'fr' ou 'en' (auto-détection via l'environnement si non précisé)."""
    raw = (lang or "").strip().lower()
    if not raw:
        for env_key in ("SCC_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
            val = os.environ.get(env_key, "").strip().lower()
            if val:
                raw = val
                break
    if raw.startswith("fr"):
        return "fr"
    return "en"


def steam_api_language(lang: Optional[str] = None) -> str:
    return "french" if normalize_lang(lang) == "fr" else "english"


STRINGS: dict[str, dict[str, str]] = {
    "fr": {
        "native_linux_label": "Natif Linux",
        "native_linux_detail": "Version Linux native disponible sur Steam.",
        "native_windows_label": "Natif Windows",
        "native_windows_detail": "Exécution native sous Windows.",
        "native_macos_label": "Natif macOS",
        "native_macos_detail": "Version macOS native disponible sur Steam.",
        "non_native_macos_label": "Non natif macOS",
        "non_native_macos_detail": "Aucune version macOS officielle sur Steam (nécessite une couche de compatibilité).",
        "proton_label": "ProtonDB : {tier}",
        "proton_ok_detail": "Fonctionne très bien via Proton sous SteamOS / Linux.",
        "proton_warn_detail": "Jouable, mais peut nécessiter quelques réglages Proton.",
        "proton_borked_detail": "Problèmes majeurs ou jeu non fonctionnel sous Linux / SteamOS.",
        "proton_unknown_label": "ProtonDB : Non évalué",
        "proton_unknown_detail": "Pas encore assez de retours communautaires sur ProtonDB.",
        "summary_incompatible": "Incompatible sous Linux / SteamOS (statut ProtonDB Borked).",
        "summary_incompatible_macos": "Non disponible nativement sur macOS.",
        "summary_insufficient": "Configuration matérielle inférieure au minimum requis.",
        "summary_recommended": "Parfait : configuration recommandée atteinte.",
        "summary_minimum_proton": "Matériel OK, mais des réglages Proton peuvent être nécessaires.",
        "summary_minimum": "Jouable en configuration minimale / intermédiaire.",
        "summary_unknown": "Données insuffisantes pour conclure automatiquement.",
        "err_invalid_appid": "AppID Steam invalide.",
        "err_fetch_steam": "Impossible de récupérer la fiche Steam pour l'AppID {appid}.",
    },
    "en": {
        "native_linux_label": "Native Linux",
        "native_linux_detail": "Native Linux version available on Steam.",
        "native_windows_label": "Native Windows",
        "native_windows_detail": "Runs natively on Windows.",
        "native_macos_label": "Native macOS",
        "native_macos_detail": "Native macOS version available on Steam.",
        "non_native_macos_label": "Not native macOS",
        "non_native_macos_detail": "No official macOS build on Steam (requires a compatibility layer).",
        "proton_label": "ProtonDB: {tier}",
        "proton_ok_detail": "Runs very well via Proton on SteamOS / Linux.",
        "proton_warn_detail": "Playable, though some Proton tweaks may be needed.",
        "proton_borked_detail": "Major issues or broken on Linux / SteamOS.",
        "proton_unknown_label": "ProtonDB: Unknown",
        "proton_unknown_detail": "Not enough community reports on ProtonDB yet.",
        "summary_incompatible": "Incompatible on Linux / SteamOS (ProtonDB Borked).",
        "summary_incompatible_macos": "No native macOS version available on Steam.",
        "summary_insufficient": "Hardware below minimum system requirements.",
        "summary_recommended": "Great: recommended system requirements met.",
        "summary_minimum_proton": "Hardware is OK, but Proton tweaks may be needed.",
        "summary_minimum": "Playable at minimum / medium settings.",
        "summary_unknown": "Not enough data to determine compatibility automatically.",
        "err_invalid_appid": "Invalid Steam AppID.",
        "err_fetch_steam": "Unable to fetch Steam store details for AppID {appid}.",
    },
}


def t(key: str, lang: Optional[str] = None, **kwargs: object) -> str:
    code = normalize_lang(lang)
    template = STRINGS[code].get(key, STRINGS["en"].get(key, key))
    return template.format(**kwargs) if kwargs else template
