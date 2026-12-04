import logging

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.plans import current_plan
from business.access import get_business
from notifications.services import mark_opened

from .evaluate import NoLocation, WeatherUnavailable, evaluate
from .risk import demo_storm
from .services import search_city

log = logging.getLogger(__name__)


class RiskView(APIView):
    def get(self, request):
        business = get_business(request)

        if settings.DEMO_MODE and request.query_params.get("simulate") == "storm":
            data = demo_storm()
            data.update({"plan": current_plan(request.user), "business_id": business.pk})
            return Response(data)

        try:
            data = evaluate(business)
        except NoLocation:
            return Response({"detail": "Defina a localização do seu negócio no perfil.", "code": "no_location"},
                            status=status.HTTP_400_BAD_REQUEST)
        except WeatherUnavailable:
            return Response({"detail": "Não conseguimos consultar a previsão agora. Tente de novo em instantes.",
                             "code": "weather_unavailable"}, status=status.HTTP_502_BAD_GATEWAY)

        if data["level"] != "none":
            mark_opened(business)  # a pessoa abriu o app depois do alerta (métrica da hipótese)
        return Response(data)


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
