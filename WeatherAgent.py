import streamlit as st
import requests

# ----- City database -----
city_coords = {
    "Sydney": (-33.8688, 151.2093),
    "Melbourne": (-37.8136, 144.9631),
    "Brisbane": (-27.4698, 153.0251),
    "Perth": (-31.9505, 115.8605),
    "Adelaide": (-34.9285, 138.6007)
}

# ----- Helper function -----
def get_weather_and_forecast(lat, lon):
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}&current_weather=true&daily=temperature_2m_max,temperature_2m_min,weathercode&timezone=Australia/Sydney"
    )
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}

# ----- Map weather codes to descriptions -----
weather_codes = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Drizzle: Light",
    53: "Drizzle: Moderate",
    55: "Drizzle: Dense",
    61: "Rain: Slight",
    63: "Rain: Moderate",
    65: "Rain: Heavy",
    71: "Snow: Slight",
    73: "Snow: Moderate",
    75: "Snow: Heavy",
    80: "Rain showers: Slight",
    81: "Rain showers: Moderate",
    82: "Rain showers: Violent",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail"
}

# ----- Streamlit GUI -----
st.title("🤖 Weather AI Agent with Forecast")
st.write("Select a city to get the current weather and a 3-day forecast:")

# Radio button for cities
city = st.radio("Choose a city:", list(city_coords.keys()))

if st.button("Get Weather & Forecast"):
    lat, lon = city_coords[city]
    data = get_weather_and_forecast(lat, lon)

    if "error" in data:
        st.error(f"Error fetching weather: {data['error']}")
    else:
        current = data["current_weather"]
        st.subheader(f"🌡️ Current Weather in {city}")
        st.success(f"Temperature: {current['temperature']}°C")
        st.info(f"Wind Speed: {current['windspeed']} km/h")
        st.write(f"Time: {current['time']}")

        st.subheader(f"📅 3-Day Forecast")
        daily = data["daily"]
        for i in range(3):
            date = daily["time"][i]
            t_max = daily["temperature_2m_max"][i]
            t_min = daily["temperature_2m_min"][i]
            code = daily["weathercode"][i]
            desc = weather_codes.get(code, "Unknown")
            st.write(f"**{date}**: {desc}, High: {t_max}°C, Low: {t_min}°C")


#python -m streamlit run WeatherAgent.py
