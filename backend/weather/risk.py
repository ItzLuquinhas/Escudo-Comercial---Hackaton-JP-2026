"""Transforma previsão + avisos em um nível de risco e uma contagem regressiva."""
import time

from django.conf import settings

NAMES = {0: "none", 1: "attention", 2: "severe"}


def _hour_level(hour, cfg):
    if hour["rain"] >= cfg["RAIN_SEVERE_MM_H"] or hour["gust"] >= cfg["GUST_SEVERE_KMH"]:
        return 2
    if hour["rain"] >= cfg["RAIN_WARN_MM_H"] or hour["gust"] >= cfg["GUST_WARN_KMH"]:
        return 1
    return 0


def assess(forecast, alerts, inmet_ok=True, now=None, horizon_hours=24):
    cfg = settings.WEATHER
    now = time.time() if now is None else now
    window = [h for h in forecast if now < h["time"] <= now + (horizon_hours + 1) * 3600]
    flagged = [(h, _hour_level(h, cfg)) for h in window]
    flagged = [(h, lv) for h, lv in flagged if lv > 0]

    level = max((lv for _, lv in flagged), default=0)
    hazards = []
    if any(h["rain"] >= cfg["RAIN_WARN_MM_H"] for h, _ in flagged):
        hazards.append("chuva")
    if any(h["gust"] >= cfg["GUST_WARN_KMH"] for h, _ in flagged):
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
        "generated_at": int(now),
        "demo": True,
    }
