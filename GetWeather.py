import requests

class WeatherAgent:
    def __init__(self, goal):
        self.goal = goal

    def think(self):
        print("🤔 Thinking...")
        if "weather" in self.goal.lower():
            return "get_weather"
        return None

    def get_weather(self, lat, lon):
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}"
            f"&longitude={lon}"
            "&current_weather=true"
        )

        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        return data["current_weather"]

    def run(self):
        print(f"🎯 Goal: {self.goal}")

        action = self.think()
        if action != "get_weather":
            print("❌ I can't handle this goal.")
            return

        # Sydney (free, hardcoded)
        lat, lon = -33.8688, 151.2093

        print("🌍 Fetching live weather...")
        weather = self.get_weather(lat, lon)

        print(
            f"🌡️ Temperature: {weather['temperature']}°C\n"
            f"💨 Wind Speed: {weather['windspeed']} km/h\n"
            f"🕒 Time: {weather['time']}"
        )


agent = WeatherAgent("Get the weather")
agent.run()

#python -m streamlit run GetWeather.py 