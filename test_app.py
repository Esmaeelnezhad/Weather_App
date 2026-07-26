import unittest
from unittest.mock import Mock, call, patch

import App
from animated_background import weather_mode_for


class WeatherAppTests(unittest.TestCase):
    def test_load_api_key_from_environment(self):
        with patch.dict(
            App.os.environ, {"ACCUWEATHER_API_KEY": " environment-key "}
        ):
            self.assertEqual(App.load_api_key(), "environment-key")

    def test_weather_modes(self):
        cases = {
            1: "clear",
            7: "cloudy",
            11: "fog",
            18: "rain",
            15: "thunder",
            22: "snow",
            99: "clear",
        }

        for icon_number, expected_mode in cases.items():
            with self.subTest(icon_number=icon_number):
                self.assertEqual(weather_mode_for(icon_number), expected_mode)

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
                "RealFeelTemperature": {"Metric": {"Value": 27.0}},
                "RelativeHumidity": 32,
                "Wind": {"Speed": {"Metric": {"Value": 8.5}}},
            }
        ]
        mock_get.side_effect = [location_response, weather_response]

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result["city"], "Tehran, Iran")
        self.assertEqual(result["temp"], 28.25)
        self.assertEqual(result["desc"], "Clear")
        self.assertEqual(result["icon"], 33)
        self.assertEqual(result["feels_like"], 27.0)
        self.assertEqual(result["humidity"], 32)
        self.assertEqual(result["wind_speed"], 8.5)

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
                    params={"language": "en-us", "details": "true"},
                    headers=headers,
                    timeout=10,
                ),
            ],
        )

    @patch("App.requests.get")
    def test_fetch_weather_api_error(self, mock_get):
        response = Mock(status_code=401)
        response.json.return_value = {
            "Message": "API authorization failed; internal details follow"
        }
        mock_get.return_value = response

        result = App.fetch_weather("Unknown", api_key="test-key")

        self.assertEqual(result, {"error": "API authorization failed."})

    @patch("App.requests.get")
    def test_network_error_does_not_expose_transport_details(self, mock_get):
        mock_get.side_effect = App.requests.RequestException(
            "proxy password and internal host details"
        )

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result, {"error": "Network request failed."})
        self.assertNotIn("proxy", result["error"])

    @patch("App.requests.get")
    def test_fetch_weather_rejects_unsafe_city_without_request(self, mock_get):
        result = App.fetch_weather("Teh\rran", api_key="test-key")

        self.assertEqual(
            result,
            {"error": "City name contains invalid characters."},
        )
        mock_get.assert_not_called()

    @patch("App.requests.get")
    def test_fetch_weather_rejects_long_city_without_request(self, mock_get):
        result = App.fetch_weather("a" * 101, api_key="test-key")

        self.assertEqual(
            result,
            {"error": "City name must be 100 characters or fewer."},
        )
        mock_get.assert_not_called()

    @patch("App.requests.get")
    def test_fetch_weather_rejects_unsafe_api_key_without_request(self, mock_get):
        result = App.fetch_weather("Tehran", api_key="key\r\ninjected-header")

        self.assertEqual(
            result,
            {"error": "AccuWeather API key is invalid."},
        )
        mock_get.assert_not_called()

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

    @patch("App.requests.get")
    def test_fetch_weather_rejects_unsafe_location_key(self, mock_get):
        location_response = Mock(status_code=200)
        location_response.json.return_value = [
            {
                "Key": "../unexpected-path",
                "LocalizedName": "Tehran",
            }
        ]
        mock_get.return_value = location_response

        result = App.fetch_weather("Tehran", api_key="test-key")

        self.assertEqual(result, {"error": "Incomplete location data received."})
        mock_get.assert_called_once()

    @patch("App.requests.get")
    def test_fetch_weather_by_location_success(self, mock_get):
        public_ip_response = Mock(status_code=200)
        public_ip_response.json.return_value = {"ip": "203.0.113.10"}
        location_response = Mock(status_code=200)
        location_response.json.return_value = {
            "Key": "210841",
            "LocalizedName": "Tehran",
            "Country": {"LocalizedName": "Iran"},
        }
        weather_response = Mock(status_code=200)
        weather_response.json.return_value = [
            {
                "WeatherText": "Clear",
                "WeatherIcon": 33,
                "Temperature": {"Metric": {"Value": 31.5}},
            }
        ]
        mock_get.side_effect = [
            public_ip_response,
            location_response,
            weather_response,
        ]

        result = App.fetch_weather_by_location(api_key="test-key")

        self.assertEqual(result["city"], "Tehran, Iran")
        self.assertEqual(result["temp"], 31.5)
        self.assertEqual(result["icon"], 33)

        headers = App.api_headers("test-key")
        self.assertEqual(
            mock_get.call_args_list,
            [
                call(
                    App.PUBLIC_IP_URL,
                    params={"format": "json"},
                    headers={},
                    timeout=10,
                ),
                call(
                    App.IP_LOCATION_URL,
                    params={"q": "203.0.113.10", "language": "en-us"},
                    headers=headers,
                    timeout=10,
                ),
                call(
                    f"{App.CURRENT_CONDITIONS_URL}/210841",
                    params={"language": "en-us", "details": "true"},
                    headers=headers,
                    timeout=10,
                ),
            ],
        )

    @patch("App.requests.get")
    def test_fetch_weather_by_location_rejects_invalid_ip(self, mock_get):
        response = Mock(status_code=200)
        response.json.return_value = {"ip": "not-an-ip"}
        mock_get.return_value = response

        result = App.fetch_weather_by_location(api_key="test-key")

        self.assertEqual(
            result,
            {"error": "Could not detect a valid public IP address."},
        )
        mock_get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
