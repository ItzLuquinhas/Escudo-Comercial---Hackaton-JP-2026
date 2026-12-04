"""Tempo seguro de conservação sem energia, com a porta FECHADA.

Referência: orientações de segurança alimentar do USDA para emergências: geladeira ~4 horas;
freezer cheio ~48 horas; freezer meio cheio ~24 horas. Para uso comercial, confirme os valores
com a vigilância sanitária do seu município e ajuste esta tabela.
"""
SAFE_HOURS = {
    ("fridge", "full"): 4, ("fridge", "half"): 4,
    ("freezer", "full"): 48, ("freezer", "half"): 24,
}
NOTE = ("Valores de referência com a porta fechada (geladeira 4 h; freezer cheio 48 h; meio cheio 24 h), "
        "conforme orientação de segurança alimentar do USDA. Confirme com a vigilância sanitária do seu município. "
        "Na dúvida, descarte alimentos perecíveis que passaram do tempo.")


def safe_hours(kind, fill):
    return SAFE_HOURS[(kind, fill)]


def equipment_state(kind, fill, started_at, now):
    total = safe_hours(kind, fill) * 3600
    elapsed = max(0, int((now - started_at).total_seconds()))
    remaining = max(0, total - elapsed)
    status = "expired" if remaining == 0 else "warning" if remaining <= total * 0.25 else "ok"
    return {
        "safe_seconds": total,
        "remaining_seconds": remaining,
        "expires_at": int(started_at.timestamp()) + total,
        "status": status,
    }
