import logging

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from business.models import Business

from .risk import assess, demo_storm
from .services import fetch_forecast, fetch_inmet_alerts, local_alerts, search_city

log = logging.getLogger(__name__)


class RiskView(APIView):
    def get(self, request):
        business = Business.objects.filter(owner=request.user).first()
        if business is None:
            return Response({"detail": "Cadastre os dados do seu negócio primeiro.", "code": "no_business"},
                            status=status.HTTP_404_NOT_FOUND)

        if settings.DEMO_MODE and request.query_params.get("simulate") == "storm":
            return Response(demo_storm())

        if business.latitude is None or business.longitude is None:
            return Response({"detail": "Defina a localização do seu negócio no perfil.", "code": "no_location"},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            forecast = fetch_forecast(float(business.latitude), float(business.longitude))
        except (requests.RequestException, KeyError, ValueError) as exc:
            log.warning("Previsão indisponível: %s", exc)
            return Response({"detail": "Não conseguimos consultar a previsão agora. Tente de novo em instantes.",
                             "code": "weather_unavailable"}, status=status.HTTP_502_BAD_GATEWAY)

        raw_alerts = fetch_inmet_alerts()
        alerts = local_alerts(raw_alerts, business.city, business.state)
        return Response(assess(forecast, alerts, inmet_ok=raw_alerts is not None))


class GeocodeView(APIView):
    def get(self, request):
        city = request.query_params.get("city", "").strip()
        if not 2 <= len(city) <= 80:
            return Response({"detail": "Digite o nome da cidade."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            return Response(search_city(city))
        except requests.RequestException as exc:
            log.warning("Geocodificação indisponível: %s", exc)
            return Response({"detail": "A busca de cidades está fora do ar. Use \"Usar minha localização\"."},
                            status=status.HTTP_502_BAD_GATEWAY)
