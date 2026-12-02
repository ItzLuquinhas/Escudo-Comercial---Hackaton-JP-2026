import json

import requests
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Baixa os avisos ativos do INMET e mostra a estrutura real do JSON (para ajustar o parser)."

    def handle(self, *args, **options):
        resp = requests.get(settings.WEATHER["INMET_URL"], timeout=20, headers={"User-Agent": "EscudoComercial/0.1"})
        self.stdout.write(f"HTTP {resp.status_code}")
        raw = resp.json()
        self.stdout.write(f"Tipo do JSON: {type(raw).__name__}")
        if isinstance(raw, dict):
            for key, value in raw.items():
                size = len(value) if hasattr(value, "__len__") else "-"
                self.stdout.write(f"  chave '{key}': {type(value).__name__} ({size})")
        sample = None
        if isinstance(raw, list) and raw:
            sample = raw[0]
        elif isinstance(raw, dict):
            sample = next((v[0] for v in raw.values() if isinstance(v, list) and v), None)
        if isinstance(sample, dict):
            self.stdout.write("\nCampos de um aviso de exemplo:")
            for key, value in sample.items():
                self.stdout.write(f"  {key}: {json.dumps(value, ensure_ascii=False)[:90]}")
        else:
            self.stdout.write("Nenhum aviso ativo agora (ou formato diferente do esperado).")
