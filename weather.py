import requests

def get_weather():
    try:
        response = requests.get('https://api.open-meteo.com/v1/forecast', params={'latitude':32.61,'longitude':-85.48,'current':'temperature_2m,precipitation,wind_speed_10m','temperature_unit':'fahrenheit','wind_speed_unit':'mph','precipitation_unit':'inch'}, timeout=4)
        response.raise_for_status()
        return response.json()['current']
    except (requests.RequestException, ValueError, KeyError):
        return None