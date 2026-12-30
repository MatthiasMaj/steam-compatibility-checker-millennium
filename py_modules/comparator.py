"""Moteur de comparaison entre le matériel local et les exigences Steam / ProtonDB."""

from __future__ import annotations

from typing import Any, Optional

from .benchmarks import infer_apu_gpu, score_cpu, score_gpu, split_alternatives
from .i18n import normalize_lang, t


def _best_required_score(req_text: Optional[str], scorer) -> tuple[Optional[int], Optional[str], str]:
    """Pour une liste d'alternatives ('GTX 1060 / RX 580'), retourne le score le plus bas."""
    if not req_text:
        return None, None, "unknown"
    alts = split_alternatives(req_text)
    if not alts:
        alts = [req_text]

    scored: list[tuple[int, str, str]] = []
    for alt in alts:
        s, label, conf = scorer(alt)
        if s is not None:
            scored.append((s, label or alt, conf))

    if not scored:
        # Tentative sur la chaîne brute
        return scorer(req_text)

    # Si une exigence GPU précise (modèle ou VRAM) est présente, ignorer les fragments purement API (ex: "OpenGL 2.1")
    non_api = [item for item in scored if not item[1].startswith("OpenGL ")]
    if non_api:
        scored = non_api

    scored.sort(key=lambda item: item[0])
    return scored[0]


def _compare_numeric(local_val: Optional[float], min_val: Optional[float], rec_val: Optional[float]) -> str:
    if local_val is None or (min_val is None and rec_val is None):
        return "unknown"
    if rec_val is not None and local_val >= rec_val:
        return "recommended"
    if min_val is not None and local_val >= min_val:
        # Si aucune config recommandée n'est indiquée (anciens jeux), large marge >= 1.5x => Vert
        if rec_val is None and local_val >= min_val * 1.5:
            return "recommended"
        return "minimum"
    if min_val is None and rec_val is not None and local_val < rec_val:
        return "minimum" if local_val >= rec_val * 0.75 else "insufficient"
    return "insufficient"


def _compare_scores(
    local_score: Optional[int],
    min_score: Optional[int],
    rec_score: Optional[int],
) -> str:
    if local_score is None or (min_score is None and rec_score is None):
        return "unknown"
    # Marge de tolérance de 5% pour absorber les petites variations de benchmark
    if rec_score is not None and local_score >= rec_score * 0.95:
        return "recommended"
    if min_score is not None and local_score >= min_score * 0.95:
        # Si aucune config recommandée n'est indiquée (anciens jeux), large marge >= 1.5x => Vert
        if rec_score is None and local_score >= min_score * 1.5:
            return "recommended"
        return "minimum"
    if min_score is None and rec_score is not None:
        return "minimum" if local_score >= rec_score * 0.65 else "insufficient"
    return "insufficient"


def _os_compat_status(
    os_platform: str,
    app_info: dict[str, Any],
    protondb: dict[str, Any],
    lang: str = "en",
) -> dict[str, Any]:
    if os_platform == "windows":
        return {
            "status": "ok",
            "label": t("native_windows_label", lang),
            "tier": "native",
            "detail": t("native_windows_detail", lang),
        }
    if os_platform == "macos":
        if bool(app_info.get("native_mac")):
            return {
                "status": "ok",
                "label": t("native_macos_label", lang),
                "tier": "native",
                "detail": t("native_macos_detail", lang),
            }
        return {
            "status": "warning",
            "label": t("non_native_macos_label", lang),
            "tier": "unknown",
            "detail": t("non_native_macos_detail", lang),
        }

    # Linux / SteamOS : natif Linux ou ProtonDB
    native_linux = bool(app_info.get("native_linux"))
    tier = (protondb.get("tier") or "unknown").lower()
    if native_linux:
        return {
            "status": "ok",
            "label": t("native_linux_label", lang),
            "tier": tier if protondb.get("available") else "native",
            "detail": t("native_linux_detail", lang),
        }
    if tier in ("platinum", "gold"):
        return {
            "status": "ok",
            "label": t("proton_label", lang, tier=tier.capitalize()),
            "tier": tier,
            "detail": t("proton_ok_detail", lang),
        }
    if tier in ("silver", "bronze"):
        return {
            "status": "warning",
            "label": t("proton_label", lang, tier=tier.capitalize()),
            "tier": tier,
            "detail": t("proton_warn_detail", lang),
        }
    if tier == "borked":
        return {
            "status": "fail",
            "label": t("proton_label", lang, tier="Borked"),
            "tier": tier,
            "detail": t("proton_borked_detail", lang),
        }
    return {
        "status": "unknown",
        "label": t("proton_unknown_label", lang),
        "tier": "unknown",
        "detail": t("proton_unknown_detail", lang),
    }


def _aggregate_hardware_verdict(
    cpu_status: str,
    gpu_status: str,
    ram_status: str,
    storage_status: str,
    cpu_specified: bool = True,
    gpu_specified: bool = True,
) -> str:
    all_statuses = [cpu_status, gpu_status, ram_status, storage_status]
    if "insufficient" in all_statuses:
        return "insufficient"
    # Ne jamais déclarer "recommended" si un CPU/GPU EXIGÉ par le jeu n'a pas pu être évalué
    if (cpu_specified and cpu_status == "unknown") or (gpu_specified and gpu_status == "unknown"):
        return "unknown"
    if "minimum" in all_statuses:
        return "minimum"
    if all(s == "unknown" for s in all_statuses):
        return "unknown"
    return "recommended"


def compare_compatibility(
    hardware: dict[str, Any],
    app_info: dict[str, Any],
    protondb: dict[str, Any],
    lang: Optional[str] = None,
) -> dict[str, Any]:
    """Produit le rapport complet de compatibilité matériel + ProtonDB."""
    norm_lang = normalize_lang(lang)
    min_req = app_info.get("minimum") or {}
    rec_req = app_info.get("recommended") or {}

    local_cpu_name = hardware["cpu"]["name"]
    local_gpu_name = hardware["gpu"]["name"]
    local_ram = hardware.get("ram_gb")
    local_free_disk = hardware.get("storage", {}).get("free_gb")

    # CPU
    cpu_local_score, cpu_local_label, cpu_local_conf = score_cpu(local_cpu_name)
    cpu_min_score, cpu_min_label, _ = _best_required_score(min_req.get("cpu"), score_cpu)
    cpu_rec_score, cpu_rec_label, _ = _best_required_score(rec_req.get("cpu"), score_cpu)
    cpu_status = _compare_scores(cpu_local_score, cpu_min_score, cpu_rec_score)

    # GPU (avec raffinement automatique pour les APU Ryzen si lspci est générique)
    gpu_local_score, gpu_local_label, gpu_local_conf = score_gpu(local_gpu_name)
    if not hardware["gpu"].get("dedicated", False):
        inferred = infer_apu_gpu(local_cpu_name)
        if inferred:
            inf_score, inf_label, inf_conf = score_gpu(inferred)
            if inf_score is not None:
                gpu_local_score, gpu_local_label, gpu_local_conf = inf_score, inf_label, inf_conf
    gpu_min_score, gpu_min_label, _ = _best_required_score(min_req.get("gpu"), score_gpu)
    gpu_rec_score, gpu_rec_label, _ = _best_required_score(rec_req.get("gpu"), score_gpu)
    gpu_status = _compare_scores(gpu_local_score, gpu_min_score, gpu_rec_score)

    # RAM
    ram_status = _compare_numeric(local_ram, min_req.get("ram_gb"), rec_req.get("ram_gb"))

    # Stockage
    storage_status = _compare_numeric(
        local_free_disk, min_req.get("storage_gb"), rec_req.get("storage_gb")
    )

    # Règle générique jeux rétro / très légers (ex: Daggerfall, Doom, jeux DOS/90s : Min RAM <= 1 Go)
    min_ram = min_req.get("ram_gb")
    rec_ram = rec_req.get("ram_gb")
    is_retro_low_spec = (
        min_ram is not None
        and min_ram <= 1.0
        and (rec_ram is None or rec_ram <= 2.0)
        and local_ram is not None
        and local_ram >= 4.0
    )
    if is_retro_low_spec:
        if cpu_status == "unknown":
            cpu_status = "recommended"
        if gpu_status == "unknown":
            gpu_status = "recommended"

    os_platform = str(hardware.get("os", {}).get("platform") or "linux").lower()
    cpu_specified = bool(min_req.get("cpu") or rec_req.get("cpu"))
    gpu_specified = bool(min_req.get("gpu") or rec_req.get("gpu"))
    hw_verdict = _aggregate_hardware_verdict(
        cpu_status,
        gpu_status,
        ram_status,
        storage_status,
        cpu_specified=cpu_specified,
        gpu_specified=gpu_specified,
    )
    proton_info = _os_compat_status(os_platform, app_info, protondb, lang=norm_lang)

    # Verdict global combinant matériel et compatibilité OS / ProtonDB
    if proton_info["status"] == "fail":
        overall = "incompatible"
        summary = (
            t("summary_incompatible_macos", norm_lang)
            if os_platform == "macos"
            else t("summary_incompatible", norm_lang)
        )
    elif hw_verdict == "insufficient":
        overall = "insufficient"
        summary = t("summary_insufficient", norm_lang)
    elif hw_verdict == "recommended" and proton_info["status"] in ("ok", "unknown"):
        overall = "recommended"
        summary = t("summary_recommended", norm_lang)
    elif hw_verdict in ("recommended", "minimum"):
        overall = "minimum"
        if proton_info["status"] == "warning":
            summary = t("summary_minimum_proton", norm_lang)
        else:
            summary = t("summary_minimum", norm_lang)
    else:
        overall = "unknown"
        summary = t("summary_unknown", norm_lang)

    return {
        "appid": app_info["appid"],
        "name": app_info["name"],
        "header_image": app_info.get("header_image"),
        "native_linux": bool(app_info.get("native_linux")),
        "lang": norm_lang,
        "overall": overall,
        "hardware_verdict": hw_verdict,
        "summary": summary,
        "protondb": {
            **protondb,
            **proton_info,
        },
        "checks": {
            "cpu": {
                "status": cpu_status,
                "local": local_cpu_name,
                "local_match": cpu_local_label,
                "local_confidence": cpu_local_conf,
                "local_score": cpu_local_score,
                "min_raw": min_req.get("cpu"),
                "min_score": cpu_min_score,
                "rec_raw": rec_req.get("cpu"),
                "rec_score": cpu_rec_score,
            },
            "gpu": {
                "status": gpu_status,
                "local": local_gpu_name,
                "local_match": gpu_local_label,
                "local_confidence": gpu_local_conf,
                "local_score": gpu_local_score,
                "min_raw": min_req.get("gpu"),
                "min_score": gpu_min_score,
                "rec_raw": rec_req.get("gpu"),
                "rec_score": gpu_rec_score,
            },
            "ram": {
                "status": ram_status,
                "local_gb": local_ram,
                "min_gb": min_req.get("ram_gb"),
                "rec_gb": rec_req.get("ram_gb"),
            },
            "storage": {
                "status": storage_status,
                "local_free_gb": local_free_disk,
                "min_gb": min_req.get("storage_gb"),
                "rec_gb": rec_req.get("storage_gb"),
            },
        },
    }
