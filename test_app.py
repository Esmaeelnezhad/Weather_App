import unittest
from unittest.mock import Mock, patch

import App


class WeatherAppTests(unittest.TestCase):
    def test_weather_colors(self):
        cases = {
            "Clear": "#FFD700",
            "Clouds": "#B0C4DE",
            "Drizzle": "#4682B4",
            "Thunderstorm": "#4F5D75",
            "Haze": "#D3D3D3",
            "Tornado": "#708090",
            "Unknown": App.DEFAULT_BACKGROUND,
        }

        for condition, expected in cases.items():
            with self.subTest(condition=condition):
                self.assertEqual(App.background_color_for(condition), expected)

    @patch("App.requests.get")
    def test_fetch_weather_success(self, mock_get):
        response = Mock(status_code=200)
        response.json.return_value = {
            "name": "Tehran",
            "main": {"temp": 28.25},
            "weather": [{"main": "Clear", "description": "clear sky"}],
        }
        mock_get.return_value = response

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result["city"], "Tehran")
        self.assertEqual(result["temp"], 28.25)
        self.assertEqual(result["condition"], "Clear")
        mock_get.assert_called_once_with(
            App.API_URL,
            params={
                "q": "Tehran",
                "appid": "test-key",
                "units": "metric",
                "lang": "en",
            },
            timeout=10,
        )

    @patch("App.requests.get")
    def test_fetch_weather_api_error(self, mock_get):
        response = Mock(status_code=404)
        response.json.return_value = {"message": "city not found"}
        mock_get.return_value = response

        result = App.fetch_weather("Unknown", api_key="test-key")

        self.assertEqual(result, {"error": "city not found"})

    @patch("App.requests.get")
    def test_fetch_weather_rejects_incomplete_data(self, mock_get):
        response = Mock(status_code=200)
        response.json.return_value = {"main": {}, "weather": []}
        mock_get.return_value = response

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result, {"error": "Incomplete weather data received."})


if __name__ == "__main__":
    unittest.main()
