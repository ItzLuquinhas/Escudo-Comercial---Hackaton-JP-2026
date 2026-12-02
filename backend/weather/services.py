"""Acesso às fontes externas de clima. Só o servidor chama essas APIs (o navegador nunca)."""
import json
import logging
import re
import unicodedata

import requests
from django.conf import settings
from django.core.cache import cache

log = logging.getLogger(__name__)
HEADERS = {"User-Agent": "EscudoComercial/0.1 (hackathon)"}


# ---------- Open-Meteo: previsão por hora ----------
def fetch_forecast(lat, lon):
    """Lista de horas: {time (epoch UTC), rain (mm), prob (%), gust (km/h)}.

    Atenção: no Open-Meteo, chuva e rajada de uma hora valem para a hora ANTERIOR ao carimbo.
    """
    cfg = settings.WEATHER
    key = f"om:{round(lat, 2)}:{round(lon, 2)}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation,precipitation_probability,wind_gusts_10m",
        "wind_speed_unit": "kmh",
        "forecast_days": 2,
        "timeformat": "unixtime",
    }
    resp = requests.get(cfg["OPEN_METEO_URL"], params=params, headers=HEADERS, timeout=cfg["TIMEOUT"])
    resp.raise_for_status()
    hourly = resp.json()["hourly"]
    data = [
        {"time": t, "rain": rain or 0, "prob": prob or 0, "gust": gust or 0}
        for t, rain, prob, gust in zip(
            hourly["time"], hourly["precipitation"], hourly["precipitation_probability"], hourly["wind_gusts_10m"]
        )
    ]
    cache.set(key, data, cfg["CACHE_SECONDS"])
    return data


def search_city(name):
    cfg = settings.WEATHER
    params = {"name": name, "count": 8, "language": "pt", "countryCode": "BR", "format": "json"}
    resp = requests.get(cfg["GEOCODING_URL"], params=params, headers=HEADERS, timeout=cfg["TIMEOUT"])
    resp.raise_for_status()
    return [
        {
            "name": r["name"],
            "region": r.get("admin1", ""),
            "latitude": round(r["latitude"], 6),
            "longitude": round(r["longitude"], 6),
        }
        for r in resp.json().get("results", [])
    ]


# ---------- INMET: avisos ativos ----------
def _norm(text):
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def _flatten(raw):
    """O JSON do INMET agrupa avisos em listas (ex.: 'hoje' e 'futuro'). Junta tudo numa lista só."""
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        items = [x for v in raw.values() if isinstance(v, list) for x in v]
    else:
        items = []
    return [x for x in items if isinstance(x, dict)]


def _normalize_alert(alert):
    # Ignora geometrias (polígonos pesados) e deixa só o texto para busca.
    light = {k: v for k, v in alert.items() if not any(s in k.lower() for s in ("polig", "polygon", "geom", "coord"))}
    blob = _norm(json.dumps(light, ensure_ascii=False, default=str))
    title = next((str(alert[k]) for k in ("descricao", "evento", "titulo", "description", "event") if alert.get(k)),
                 "Aviso meteorológico do INMET")
    if "grande perigo" in blob or "vermelh" in blob:
        severity = 3
    elif "laranja" in blob or ("perigo" in blob and "perigo potencial" not in blob):
        severity = 2
    else:
        severity = 1
    return {"title": title[:200], "severity": severity, "blob": blob}


def fetch_inmet_alerts():
    """Devolve a lista normalizada, ou None se o INMET estiver fora do ar."""
    cfg = settings.WEATHER
    cached = cache.get("inmet:active")
    if cached is not None:
        return cached["alerts"]
    try:
        resp = requests.get(cfg["INMET_URL"], headers=HEADERS, timeout=cfg["TIMEOUT"])
        resp.raise_for_status()
        alerts = [_normalize_alert(a) for a in _flatten(resp.json())]
    except (requests.RequestException, ValueError) as exc:
        log.warning("INMET indisponível: %s", exc)
        cache.set("inmet:active", {"alerts": None}, 60)  # não insiste a cada requisição
        return None
    cache.set("inmet:active", {"alerts": alerts}, cfg["CACHE_SECONDS"])
    return alerts


def local_alerts(alerts, city, state):
    """Filtra os avisos que citam a cidade (scope=city) ou só o estado (scope=state)."""
    city_n, state_n = _norm(city).strip(), state.lower()
    found = []
    for a in alerts or []:
        if not re.search(rf"\b{re.escape(state_n)}\b", a["blob"]):
            continue
        scope = "city" if city_n and city_n in a["blob"] else "state"
        found.append({"title": a["title"], "severity": a["severity"], "scope": scope, "source": "INMET"})
    return found
