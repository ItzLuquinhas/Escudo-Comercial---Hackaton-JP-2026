"""Texto dos alertas. Sem banco de dados: recebe objetos simples (fácil de testar)."""


def human_duration(seconds):
    seconds = max(0, int(seconds))
    hours, minutes = seconds // 3600, (seconds % 3600) // 60
    return f"{hours}h{minutes:02d}" if hours else f"{max(minutes, 1)} min"


def compose_alert(business_name, risk, steps, now):
    """risk: dict do assess(); steps: lista de textos dos próximos passos. Devolve (título, corpo)."""
    severe = risk["level"] == "severe"
    title = "Risco severo na sua região" if severe else "Atenção: tempo instável previsto"
    names = [{"chuva": "da chuva forte", "vento": "do vento forte"}[h] for h in risk.get("hazards", [])]
    lines = []
    if risk.get("starts_at"):
        left = risk["starts_at"] - now
        if left >= 120:
            what = " e ".join(names) if names else "do evento"
            verb = "chegarem" if len(names) > 1 else "chegar"
            lines.append(f"Você tem {human_duration(left)} antes {what} {verb} a {business_name}.")
        else:
            lines.append(f"O evento pode estar atingindo {business_name} agora.")
    else:
        lines.append(f"Há um aviso ativo para a região de {business_name}.")
    if risk.get("power_outage_risk"):
        lines.append("Risco de queda de energia: prepare o Modo Apagão.")
    if steps:
        lines.append("Faça agora:")
        lines += [f"{i}) {text}" for i, text in enumerate(steps, 1)]
    return title, "\n".join(lines)
