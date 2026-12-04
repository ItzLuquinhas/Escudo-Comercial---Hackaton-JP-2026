"""Limiares de alerta por tipo de negócio (recurso do plano Pro).

Premissas iniciais, para calibrar com a Defesa Civil local:
- estoque no chão ou ramo alimentício/mercado: alagamento causa mais perda, então o alerta de chuva vem antes;
- vitrine de vidro: o vento forte é mais perigoso, então o alerta de rajada vem antes;
- freezers ou máquinas: queda de energia costuma acompanhar vento forte e temporais severos.
"""
FLOOR_STOCK_RAIN_FACTOR = 0.7
GLASS_FRONT_GUST_FACTOR = 0.85


def base_thresholds(cfg):
    return {
        "rain_warn": cfg["RAIN_WARN_MM_H"], "rain_severe": cfg["RAIN_SEVERE_MM_H"],
        "gust_warn": cfg["GUST_WARN_KMH"], "gust_severe": cfg["GUST_SEVERE_KMH"],
    }


def thresholds_for(business, personalized, cfg):
    t = base_thresholds(cfg)
    if not personalized:
        return t
    if business.has_floor_stock or business.sector in ("alimentacao", "mercado"):
        t["rain_warn"] = round(t["rain_warn"] * FLOOR_STOCK_RAIN_FACTOR, 1)
        t["rain_severe"] = round(t["rain_severe"] * FLOOR_STOCK_RAIN_FACTOR, 1)
    if business.has_glass_front:
        t["gust_warn"] = round(t["gust_warn"] * GLASS_FRONT_GUST_FACTOR)
        t["gust_severe"] = round(t["gust_severe"] * GLASS_FRONT_GUST_FACTOR)
    return t


def power_sensitive(business):
    return bool(business.has_freezers or business.has_machines)
