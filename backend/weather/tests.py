import time
from unittest.mock import patch

from django.test import override_settings

from core.testing import BaseTestCase as TestCase
from core.testing import api_for, make_business, make_pro, make_user


def forecast_with(rain_mm):
    now = time.time()
    hours = [{"time": now + 3600 * k, "rain": 0, "prob": 0, "gust": 10} for k in range(1, 30)]
    hours[3]["rain"] = rain_mm
    return hours


@patch("weather.evaluate.fetch_inmet_alerts", return_value=[])
class RiskTests(TestCase):
    def test_free_plan_uses_basic_thresholds(self, _):
        user = make_user()
        business = make_business(user)
        with patch("weather.evaluate.fetch_forecast", return_value=forecast_with(8)):
            data = api_for(user).get(f"/api/weather/risk/?business={business.pk}").json()
        self.assertEqual((data["level"], data["personalized"]), ("none", False))

    def test_pro_plan_gets_personalized_alert(self, _):
        user = make_user()
        make_pro(user)
        business = make_business(user)  # alimentação com estoque no chão: alerta de chuva mais cedo
        with patch("weather.evaluate.fetch_forecast", return_value=forecast_with(8)):
            data = api_for(user).get(f"/api/weather/risk/?business={business.pk}").json()
        self.assertEqual((data["level"], data["personalized"]), ("attention", True))
        self.assertIsNotNone(data["starts_at"])

    def test_cannot_read_risk_of_other_users_business(self, _):
        business = make_business(make_user("a@example.com"))
        r = api_for(make_user("b@example.com")).get(f"/api/weather/risk/?business={business.pk}")
        self.assertEqual(r.status_code, 404)

    def test_no_location(self, _):
        user = make_user()
        business = make_business(user, latitude=None, longitude=None)
        r = api_for(user).get(f"/api/weather/risk/?business={business.pk}")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "no_location"))

    @override_settings(DEMO_MODE=True)
    def test_demo_mode_simulation(self, _):
        user = make_user()
        business = make_business(user)
        data = api_for(user).get(f"/api/weather/risk/?business={business.pk}&simulate=storm").json()
        self.assertEqual((data["level"], data["demo"]), ("severe", True))

    @override_settings(DEMO_MODE=False)
    def test_simulation_ignored_outside_demo(self, _):
        user = make_user()
        business = make_business(user)
        with patch("weather.evaluate.fetch_forecast", return_value=forecast_with(0)):
            data = api_for(user).get(f"/api/weather/risk/?business={business.pk}&simulate=storm").json()
        self.assertEqual(data["demo"], False)
