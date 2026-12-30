"""Base locale de scores relatifs CPU/GPU et estimation par heuristique.

Les scores sont normalisés à titre indicatif (ex: GTX 1060 ≈ 260, RTX 3060 ≈ 470,
RTX 4070 ≈ 720 ; i5-8400 ≈ 300, Ryzen 5 5600 ≈ 500). Ils servent à comparer
relativement la configuration locale aux exigences Steam.
"""

from __future__ import annotations

import re
from typing import Optional

# Scores relatifs GPU (ordre du plus spécifique au plus générique lors du matching)
GPU_SCORES: list[tuple[str, int]] = [
    # NVIDIA RTX 50
    ("rtx 5090", 1150),
    ("rtx 5080", 980),
    ("rtx 5070 ti", 860),
    ("rtx 5070", 790),
    ("rtx 5060 ti", 650),
    ("rtx 5060", 570),
    # NVIDIA RTX 40
    ("rtx 4090", 1000),
    ("rtx 4080 super", 890),
    ("rtx 4080", 870),
    ("rtx 4070 ti super", 790),
    ("rtx 4070 ti", 760),
    ("rtx 4070 super", 730),
    ("rtx 4070", 690),
    ("rtx 4060 ti", 580),
    ("rtx 4060", 500),
    ("rtx 4050", 390),
    # NVIDIA RTX 30
    ("rtx 3090 ti", 800),
    ("rtx 3090", 760),
    ("rtx 3080 ti", 740),
    ("rtx 3080", 690),
    ("rtx 3070 ti", 620),
    ("rtx 3070", 580),
    ("rtx 3060 ti", 530),
    ("rtx 3060", 450),
    ("rtx 3050 ti", 340),
    ("rtx 3050", 310),
    # NVIDIA RTX 20
    ("rtx 2080 ti", 600),
    ("rtx 2080 super", 540),
    ("rtx 2080", 510),
    ("rtx 2070 super", 480),
    ("rtx 2070", 430),
    ("rtx 2060 super", 410),
    ("rtx 2060", 370),
    # NVIDIA GTX 16 / 10 / 9 / 7 / 6
    ("gtx 1660 ti", 320),
    ("gtx 1660 super", 315),
    ("gtx 1660", 295),
    ("gtx 1650 super", 265),
    ("gtx 1650", 215),
    ("gtx 1080 ti", 470),
    ("gtx 1080", 390),
    ("gtx 1070 ti", 360),
    ("gtx 1070", 330),
    ("gtx 1060", 260),
    ("gtx 1050 ti", 180),
    ("gtx 1050", 150),
    ("gtx 980 ti", 310),
    ("gtx 980", 265),
    ("gtx 970", 230),
    ("gtx 960", 160),
    ("gtx 950", 130),
    ("gtx 780 ti", 200),
    ("gtx 780", 180),
    ("gtx 770", 150),
    ("gtx 760", 120),
    ("gtx 750 ti", 105),
    ("gtx 660", 90),
    # AMD RX 7000
    ("rx 7900 xtx", 890),
    ("rx 7900 xt", 800),
    ("rx 7900 gre", 720),
    ("rx 7800 xt", 680),
    ("rx 7700 xt", 590),
    ("rx 7600 xt", 460),
    ("rx 7600", 435),
    # AMD RX 6000
    ("rx 6950 xt", 740),
    ("rx 6900 xt", 700),
    ("rx 6800 xt", 660),
    ("rx 6800", 590),
    ("rx 6750 xt", 550),
    ("rx 6700 xt", 520),
    ("rx 6700", 460),
    ("rx 6650 xt", 440),
    ("rx 6600 xt", 420),
    ("rx 6600", 390),
    ("rx 6500 xt", 240),
    ("rx 6400", 190),
    # AMD RX 5000 / Vega / 500 / 400
    ("rx 5700 xt", 450),
    ("rx 5700", 400),
    ("rx 5600 xt", 360),
    ("rx 5500 xt", 265),
    ("rx vega 64", 360),
    ("rx vega 56", 320),
    ("rx 590", 265),
    ("rx 580", 245),
    ("rx 570", 215),
    ("rx 560", 130),
    ("rx 480", 230),
    ("rx 470", 200),
    ("r9 390", 210),
    ("r9 290", 190),
    # AMD iGPU / APU & noms de code lspci courants
    ("radeon 890m", 240),
    ("strix point", 240),
    ("radeon 780m", 210),
    ("hawk point", 210),
    ("phoenix", 205),
    ("radeon 760m", 170),
    ("radeon 680m", 180),
    ("rembrandt", 175),
    ("vega 11", 115),
    ("vega 8", 95),
    ("vega 7", 105),
    ("raven ridge", 105),
    ("picasso", 110),
    ("renoir", 100),
    ("cezanne", 110),
    ("barcelo", 105),
    ("radeon vega series", 100),
    # Noms de code GPU dédiés AMD (lspci)
    ("navi 31", 800),
    ("navi 32", 630),
    ("navi 33", 435),
    ("navi 21", 660),
    ("navi 22", 520),
    ("navi 23", 400),
    ("polaris 20", 240),
    ("polaris 10", 225),
    # Intel Arc / iGPU
    ("arc b580", 470),
    ("arc b570", 410),
    ("arc a770", 430),
    ("arc a750", 395),
    ("arc a580", 330),
    ("arc a380", 190),
    ("iris xe", 110),
    ("uhd 770", 75),
    ("uhd 730", 60),
    ("uhd 630", 50),
    ("uhd 620", 42),
    ("hd 4000", 25),
    # Apple Silicon GPU (M1 - M4)
    ("apple m4 max", 620),
    ("apple m4 pro", 430),
    ("apple m4", 290),
    ("apple m3 ultra", 760),
    ("apple m3 max", 560),
    ("apple m3 pro", 380),
    ("apple m3", 250),
    ("apple m2 ultra", 670),
    ("apple m2 max", 470),
    ("apple m2 pro", 320),
    ("apple m2", 210),
    ("apple m1 ultra", 560),
    ("apple m1 max", 390),
    ("apple m1 pro", 270),
    ("apple m1", 175),
    # Valve Steam Deck APU (pour référence)
    ("custom amd gpu 0405", 190),
    ("vangogh", 190),
]

# Scores relatifs CPU (référence approx.)
CPU_SCORES: list[tuple[str, int]] = [
    # AMD Ryzen 9 / 7 / 5 / 3
    ("9950x", 920),
    ("9900x", 840),
    ("9800x3d", 950),
    ("9700x", 740),
    ("9600x", 680),
    ("7950x3d", 910),
    ("7950x", 870),
    ("7900x", 800),
    ("7800x3d", 890),
    ("7700x", 700),
    ("7600x", 630),
    ("7600", 600),
    ("7500f", 580),
    ("5950x", 700),
    ("5900x", 660),
    ("5800x3d", 710),
    ("5800x", 590),
    ("5700x3d", 650),
    ("5700x", 560),
    ("5600x", 520),
    ("5600", 500),
    ("5500", 430),
    ("3900x", 540),
    ("3700x", 460),
    ("3600x", 415),
    ("3600", 400),
    ("3300x", 350),
    ("3100", 300),
    ("2700x", 380),
    ("2600x", 340),
    ("2600", 320),
    ("1700", 290),
    ("1600", 260),
    ("1500x", 220),
    ("1400", 200),
    ("1200", 160),
    # AMD Ryzen APU (G / PRO G)
    ("8700g", 660),
    ("8600g", 560),
    ("8500g", 440),
    ("5700g", 500),
    ("5600g", 440),
    ("4600g", 350),
    ("3400g", 245),
    ("3200g", 190),
    ("2400g", 225),
    ("2200g", 175),
    ("fx-8350", 170),
    ("fx-6300", 130),
    # Intel Core i9 / i7 / i5 / i3
    ("i9-14900", 900),
    ("i7-14700", 810),
    ("i5-14600", 700),
    ("i5-14400", 570),
    ("i9-13900", 870),
    ("i7-13700", 770),
    ("i5-13600", 670),
    ("i5-13400", 550),
    ("i3-13100", 430),
    ("i9-12900", 760),
    ("i7-12700", 690),
    ("i5-12600", 610),
    ("i5-12400", 510),
    ("i3-12100", 410),
    ("i9-11900", 560),
    ("i7-11700", 520),
    ("i5-11600", 490),
    ("i5-11400", 440),
    ("i9-10900", 540),
    ("i7-10700", 480),
    ("i5-10600", 430),
    ("i5-10400", 390),
    ("i3-10100", 310),
    ("i9-9900", 500),
    ("i7-9700", 440),
    ("i5-9600", 370),
    ("i5-9400", 340),
    ("i7-8700", 410),
    ("i5-8600", 340),
    ("i5-8400", 300),
    ("i3-8100", 230),
    ("i7-7700", 300),
    ("i5-7600", 245),
    ("i5-7400", 215),
    ("i7-6700", 275),
    ("i5-6600", 225),
    ("i5-6400", 195),
    ("i7-4790", 240),
    ("i7-4770", 225),
    ("i5-4690", 195),
    ("i5-4590", 185),
    ("i5-4460", 170),
    ("i7-3770", 195),
    ("i5-3570", 155),
    ("i5-3470", 150),
    ("i7-2600", 170),
    ("i5-2500", 135),
    ("i5-2400", 125),
    ("i3-7100", 165),
    ("i3-6100", 150),
    ("i3-4130", 130),
    ("i3-2100", 100),
    # Apple Silicon CPU (M1 - M4)
    ("m4 max", 880),
    ("m4 pro", 790),
    ("m4", 660),
    ("m3 ultra", 920),
    ("m3 max", 820),
    ("m3 pro", 710),
    ("m3", 580),
    ("m2 ultra", 830),
    ("m2 max", 720),
    ("m2 pro", 640),
    ("m2", 510),
    ("m1 ultra", 740),
    ("m1 max", 630),
    ("m1 pro", 560),
    ("m1", 460),
]


def _normalize(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[®™]", "", s)
    s = re.sub(r"\b(nvidia|geforce|amd|radeon|intel|core|processor|cpu|gpu|graphics)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _is_laptop_part(text: str) -> bool:
    low = text.lower()
    return bool(re.search(r"\b(laptop|mobile|max-q)\b|\d{4}[hsu]\b", low))


def score_gpu(raw_name: str) -> tuple[Optional[int], Optional[str], str]:
    """Retourne (score, label_trouvé, confiance: exact|estimated|unknown)."""
    if not raw_name:
        return None, None, "unknown"

    low = raw_name.lower()
    # Normalise les variantes sans espace ou sans préfixe RX ("Radeon 6700XT" -> "radeon rx 6700 xt")
    norm = re.sub(r"(\d{4})(xtx|xt|gre)\b", r"\1 \2", low)
    norm = re.sub(r"\bradeon\s+(?!rx\b|r[579]\b|hd\b|vega\b|pro\b)([4-9]\d{3})\b", r"radeon rx \1", norm)

    # 1. Correspondance directe dans la table
    for key, base_score in GPU_SCORES:
        if key in low or key in norm:
            score = base_score
            # Légère pondération pour les versions mobiles / laptop
            if any(m in low for m in ("laptop", "mobile", "max-q")) and "custom amd" not in key:
                score = int(score * 0.85)
            return score, key.upper(), "exact"

    # 2. Correspondance heuristique RTX/GTX/RX si variante non listée
    m = re.search(r"\brtx\s*(\d)(\d)(\d0)\b", norm)
    if m:
        gen, tier = int(m.group(1)), int(m.group(2))
        est = 150 + gen * 100 + tier * 55
        if any(k in low for k in ("laptop", "mobile")):
            est = int(est * 0.85)
        return est, f"RTX {m.group(1)}{m.group(2)}{m.group(3)}", "estimated"

    m = re.search(r"\brx\s*(\d)(\d)\d0\b", norm)
    if m:
        gen, tier = int(m.group(1)), int(m.group(2))
        est = 100 + (gen - 4) * 90 + tier * 60
        return max(120, est), m.group(0).upper(), "estimated"

    # 3. GPU anciens / séries historiques UNIQUEMENT (< 2000 ou préfixe ATI / X)
    m = re.search(r"\bgeforce\s*(?:s[eé]ries?\s*)?([5-9])\b", norm)
    if m:
        series = int(m.group(1))
        return 10 + (series - 5) * 10, f"GeForce {series} series", "estimated"

    m = re.search(r"\bgeforce\s*([6-9])\d{3}\b", norm)
    if m:
        series = int(m.group(1))
        return 15 + (series - 6) * 8, f"GeForce {series}000", "estimated"

    m = re.search(r"\b(?:ati\s*(?:s[eé]ries?\s*)?x?(\d{3,4})|radeon\s+x(\d{3,4}))(?:xt|pro|hd)?\b", norm)
    if m:
        num = int(m.group(1) or m.group(2))
        if num < 2000:
            return 20, m.group(0).upper(), "estimated"

    m = re.search(r"\b(?:amd|ati|radeon)\s*hd\s*([2-7])[x\d]{3}\b", norm)
    if m:
        gen = int(m.group(1))
        return max(15, (gen - 1) * 14), f"Radeon HD {gen}000", "estimated"

    m = re.search(r"\bintel\s*hd\s*(?:graphics\s*)?([2-5])\d{3}\b", norm)
    if m:
        gen = int(m.group(1))
        return max(15, (gen - 1) * 10), f"Intel HD {gen}000", "estimated"

    if any(k in low for k in ("shader model 3", "shader model 2", "directx 9", "dx9")):
        return 20, "DirectX 9 GPU", "estimated"

    # 4. Exigences génériques par VRAM ("4 GB of VRAM minimum") ou OpenGL ("OpenGL 2.1")
    m = re.search(r"\b(\d{1,2})\s*(?:gb|go)\s*(?:of\s*)?(?:vram|video\s*(?:ram|memory)|m[eé]moire\s*vid[eé]o|dedicated)\b", low)
    if not m:
        m = re.search(r"\b(?:vram|video\s*(?:ram|memory))\s*(?:of|:)?\s*(\d{1,2})\s*(?:gb|go)\b", low)
    if m:
        vram_gb = int(m.group(1))
        vram_map = {1: 45, 2: 75, 3: 110, 4: 120 if ("opengl 2" in low or "2012" in low) else 150, 6: 230, 8: 310, 10: 400, 12: 470, 16: 600}
        est = vram_map.get(vram_gb, max(45, vram_gb * 38))
        return est, f"{vram_gb} GB VRAM GPU", "estimated"

    m = re.search(r"\b(128|256|512)\s*(?:mb|mo)\b", low)
    if m:
        return 18, f"{m.group(1)} MB GPU", "estimated"

    m = re.search(r"\bopen\s*gl\s*([2-4])(?:\.\d)?\b", low)
    if m:
        gl_major = int(m.group(1))
        return {2: 30, 3: 55, 4: 90}[gl_major], f"OpenGL {gl_major} GPU", "estimated"

    return None, None, "unknown"


def score_cpu(raw_name: str) -> tuple[Optional[int], Optional[str], str]:
    """Retourne (score, label_trouvé, confiance: exact|estimated|unknown)."""
    if not raw_name:
        return None, None, "unknown"

    low = raw_name.lower()
    # Normalise "i5 8400" / "i7 12700k" -> "i5-8400" / "i7-12700k"
    norm = re.sub(r"\bi([3579])\s+(\d{4,5})", r"i\1-\2", low)
    laptop = _is_laptop_part(norm)

    # 1. Correspondance directe (avec protection des clés numériques Ryzen nues contre "i7-2600K" ou "2600 MHz")
    for key, base_score in CPU_SCORES:
        if key.isdigit():
            # Une clé purement numérique (ex: "2600") ne doit jamais matcher "i7-2600K" ni "2600 MHz"
            if re.search(rf"(?:i[3579]-|fx-|core\s*2\s*){re.escape(key)}\b", norm):
                continue
            if re.search(rf"\b{re.escape(key)}\s*mhz\b", norm):
                continue
            matched = bool(re.search(rf"(?<![a-z0-9-]){re.escape(key)}(?![a-z0-9])", norm))
        else:
            matched = key in norm
        if matched:
            score = int(base_score * 0.88) if laptop else base_score
            return score, key.upper(), "exact"

    # 2. Heuristique Intel Core i3/i5/i7/i9-XXXXX
    m = re.search(r"\bi([3579])[-\s]?(\d{1,2})\d{3}\w*\b", norm)
    if m:
        tier = int(m.group(1))
        gen = int(m.group(2))
        est = 80 + gen * 32 + tier * 24
        if laptop:
            est = int(est * 0.88)
        return est, f"i{tier} {gen}th gen", "estimated"

    # 3. Heuristique Intel Core Ultra
    m = re.search(r"\bultra\s*([579])\s*(\d{3})\w*\b", low)
    if m:
        tier = int(m.group(1))
        est = 500 + tier * 30
        if laptop:
            est = int(est * 0.9)
        return est, f"Core Ultra {tier}", "estimated"

    # 4. Heuristique AMD Ryzen X (PRO) YYYY
    m = re.search(r"\bryzen\s*([3579])\s+(?:pro\s+)?(\d)\d{3}\w*\b", low)
    if m:
        tier = int(m.group(1))
        gen = int(m.group(2))
        est = 120 + gen * 55 + tier * 28
        if laptop:
            est = int(est * 0.88)
        return est, f"Ryzen {tier} {gen}000", "estimated"

    # 5. Fallback générique ("quad core", "double cœur", "dual core", "4 cores", "2.0 GHz")
    if any(k in low for k in ("octa", "8 core", "8-core", "8 cœur", "8 coeur")):
        return 350, "8 cœurs", "estimated"
    if any(k in low for k in ("hexa", "6 core", "6-core", "6 cœur", "6 coeur")):
        return 280, "6 cœurs", "estimated"
    if any(k in low for k in ("quad", "4 core", "4-core", "4 cœur", "4 coeur")):
        return 170, "4 cœurs", "estimated"
    if any(k in low for k in ("triple", "tri-core", "3 core", "3 cœur", "3 coeur")):
        return 125, "3 cœurs", "estimated"
    if any(k in low for k in ("dual", "double cœur", "double coeur", "2 core", "2-core", "2 cœur", "2 coeur")):
        return 100, "2 cœurs", "estimated"
    if any(k in low for k in ("single core", "single-core", "mono cœur", "mono coeur", "pentium", "celeron", "athlon")):
        return 60, "CPU ancien", "estimated"
    m = re.search(r"\b(\d+(?:[.,]\d+)?)\s*ghz\b", low)
    if m:
        ghz = float(m.group(1).replace(",", "."))
        return max(50, min(180, int(ghz * 40))), f"{ghz} GHz", "estimated"

    return None, None, "unknown"


def split_alternatives(text: str) -> list[str]:
    """Découpe une exigence Steam type 'GTX 1060 / RX 580 or better' en alternatives."""
    if not text:
        return []
    cleaned = re.sub(
        r"\b(or better|or equivalent|or higher|ou mieux|ou équivalent|ou supérieur|minimum|recommended)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    parts = re.split(r"\s*(?:/|,|\bor\b|\bou\b|\|)\s*", cleaned, flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip() and len(p.strip()) >= 3]


APU_IGPU_MAP: list[tuple[str, str]] = [
    ("8700g", "Radeon 780M"),
    ("8600g", "Radeon 760M"),
    ("5700g", "Vega 8"),
    ("5600g", "Vega 7"),
    ("4600g", "Vega 7"),
    ("3400g", "Vega 11"),
    ("3200g", "Vega 8"),
    ("2400g", "Vega 11"),
    ("2200g", "Vega 8"),
]


def infer_apu_gpu(cpu_name: str) -> Optional[str]:
    """Déduit l'iGPU exact à partir du modèle d'APU Ryzen (ex: 2400G -> Vega 11)."""
    low = (cpu_name or "").lower()
    for cpu_key, igpu_name in APU_IGPU_MAP:
        if cpu_key in low:
            return igpu_name
    return None
