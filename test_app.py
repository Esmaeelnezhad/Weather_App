import unittest
from unittest.mock import Mock, call, patch

import App


class WeatherAppTests(unittest.TestCase):
    def test_load_api_key_from_environment(self):
        with patch.dict(
            App.os.environ, {"ACCUWEATHER_API_KEY": " environment-key "}
        ):
            self.assertEqual(App.load_api_key(), "environment-key")

    def test_weather_colors(self):
        cases = {
            1: "#FFD700",
            7: "#B0C4DE",
            11: "#D3D3D3",
            18: "#4682B4",
            15: "#4F5D75",
            22: "#F0F8FF",
            32: "#778899",
            99: App.DEFAULT_BACKGROUND,
        }

        for icon_number, expected in cases.items():
            with self.subTest(icon_number=icon_number):
                self.assertEqual(App.background_color_for(icon_number), expected)

    @patch("App.requests.get")
    def test_fetch_weather_success(self, mock_get):
        location_response = Mock(status_code=200)
        location_response.json.return_value = [
            {
                "Key": "210841",
                "LocalizedName": "Tehran",
                "Country": {"LocalizedName": "Iran"},
            }
        ]
        weather_response = Mock(status_code=200)
        weather_response.json.return_value = [
            {
                "WeatherText": "Clear",
                "WeatherIcon": 33,
                "Temperature": {"Metric": {"Value": 28.25}},
            }
        ]
        mock_get.side_effect = [location_response, weather_response]

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result["city"], "Tehran, Iran")
        self.assertEqual(result["temp"], 28.25)
        self.assertEqual(result["desc"], "Clear")
        self.assertEqual(result["icon"], 33)

        headers = {
            "Authorization": "Bearer test-key",
            "Accept-Encoding": "gzip,deflate",
        }
        self.assertEqual(
            mock_get.call_args_list,
            [
                call(
                    App.LOCATION_SEARCH_URL,
                    params={"q": "Tehran", "language": "en-us"},
                    headers=headers,
                    timeout=10,
                ),
                call(
                    f"{App.CURRENT_CONDITIONS_URL}/210841",
                    params={"language": "en-us", "details": "false"},
                    headers=headers,
                    timeout=10,
                ),
            ],
        )

    @patch("App.requests.get")
    def test_fetch_weather_api_error(self, mock_get):
        response = Mock(status_code=401)
        response.json.return_value = {"Message": "API authorization failed"}
        mock_get.return_value = response

        result = App.fetch_weather("Unknown", api_key="test-key")

        self.assertEqual(result, {"error": "API authorization failed"})

    @patch("App.requests.get")
    def test_fetch_weather_city_not_found(self, mock_get):
        location_response = Mock(status_code=200)
        location_response.json.return_value = []
        mock_get.return_value = location_response

        result = App.fetch_weather("Unknown", api_key="test-key")

        self.assertEqual(result, {"error": "City not found."})
        mock_get.assert_called_once()

    @patch("App.requests.get")
    def test_fetch_weather_rejects_incomplete_conditions(self, mock_get):
        location_response = Mock(status_code=200)
        location_response.json.return_value = [
            {"Key": "210841", "LocalizedName": "Tehran"}
        ]
        weather_response = Mock(status_code=200)
        weather_response.json.return_value = [{"WeatherText": "Clear"}]
        mock_get.side_effect = [location_response, weather_response]

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result, {"error": "Incomplete weather data received."})


if __name__ == "__main__":
    unittest.main()
