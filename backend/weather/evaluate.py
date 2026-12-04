"""Avalia o risco de UM estabelecimento. Usado pela tela inicial e pelo envio automático de alertas."""
import requests
from django.conf import settings

from billing.plans import current_plan

from .profiles import power_sensitive, thresholds_for
from .risk import assess
from .services import fetch_forecast, fetch_inmet_alerts, local_alerts


class WeatherUnavailable(Exception):
    pass


class NoLocation(Exception):
    pass


def evaluate(business):
    if business.latitude is None or business.longitude is None:
        raise NoLocation()
    plan = current_plan(business.owner)
    personalized = bool(settings.PLANS[plan]["personalized_alerts"])
    try:
        forecast = fetch_forecast(float(business.latitude), float(business.longitude))
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise WeatherUnavailable() from exc
    raw = fetch_inmet_alerts()
    alerts = local_alerts(raw, business.city, business.state)
    result = assess(
        forecast, alerts, inmet_ok=raw is not None,
        thresholds=thresholds_for(business, personalized, settings.WEATHER),
        power_sensitive=personalized and power_sensitive(business),
    )
    result.update({"plan": plan, "personalized": personalized, "business_id": business.pk})
    return result
