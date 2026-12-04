"""Transforma previsão + avisos em um nível de risco e uma contagem regressiva."""
import time

from django.conf import settings

from .profiles import base_thresholds

NAMES = {0: "none", 1: "attention", 2: "severe"}


def _hour_level(hour, t):
    if hour["rain"] >= t["rain_severe"] or hour["gust"] >= t["gust_severe"]:
        return 2
    if hour["rain"] >= t["rain_warn"] or hour["gust"] >= t["gust_warn"]:
        return 1
    return 0


def assess(forecast, alerts, inmet_ok=True, now=None, horizon_hours=24, thresholds=None, power_sensitive=False):
    t = thresholds or base_thresholds(settings.WEATHER)
    now = time.time() if now is None else now
    window = [h for h in forecast if now < h["time"] <= now + (horizon_hours + 1) * 3600]
    flagged = [(h, _hour_level(h, t)) for h in window]
    flagged = [(h, lv) for h, lv in flagged if lv > 0]

    level = max((lv for _, lv in flagged), default=0)
    hazards = []
    if any(h["rain"] >= t["rain_warn"] for h, _ in flagged):
        hazards.append("chuva")
    if any(h["gust"] >= t["gust_warn"] for h, _ in flagged):
        hazards.append("vento")

    starts_at = None
    if flagged:
        first = min(flagged, key=lambda x: x[0]["time"])[0]
        starts_at = int(max(now, first["time"] - 3600))  # o valor da hora vale para a hora anterior

    # Aviso do INMET que cita a cidade eleva o nível; aviso só do estado apenas informa.
    city_alerts = [a for a in alerts if a["scope"] == "city"]
    inmet_level = max((2 if a["severity"] >= 3 else 1 if a["severity"] >= 2 else 0 for a in city_alerts), default=0)
    level = max(level, inmet_level)

    return {
        "level": NAMES[level],
        "hazards": hazards,
        "starts_at": starts_at,
        "max_rain_mm_h": round(max((h["rain"] for h in window), default=0), 1),
        "max_gust_kmh": round(max((h["gust"] for h in window), default=0)),
        "alerts": alerts,
        "sources": ["Open-Meteo"] + (["INMET"] if inmet_ok else []),
        # Heurística: queda de energia costuma acompanhar vento forte ou temporal severo.
        "power_outage_risk": bool(power_sensitive and level > 0 and ("vento" in hazards or level == 2)),
        "generated_at": int(now),
        "demo": False,
    }


def demo_storm(now=None):
    now = time.time() if now is None else now
    return {
        "level": "severe",
        "hazards": ["chuva", "vento"],
        "starts_at": int(now + 1 * 3600 + 48 * 60 + 15),
        "max_rain_mm_h": 32.0,
        "max_gust_kmh": 78,
        "alerts": [{"title": "Simulação: chuvas intensas e ventos fortes", "severity": 2, "scope": "city", "source": "Simulação"}],
        "sources": ["Simulação"],
        "power_outage_risk": True,
        "generated_at": int(now),
        "demo": True,
    }
