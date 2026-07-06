import requests
import numpy as np
from collections import defaultdict

URL = "https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.41&hourly=relative_humidity_2m,apparent_temperature,precipitation_probability,cloud_cover,visibility,wind_speed_10m,precipitation,wind_gusts_10m,weather_code,is_day&forecast_days=14"


def clamp(x, a=0, b=1):
    return max(a, min(b, x))


def hour_score(temp, precip_prob, precip, cloud, wind, gust, visibility, weather_code, is_day):
    # 1. comfort (bell curve around ~20°C)
    comfort = np.exp(-((temp - 22) ** 2) / 50)

    # 2. rain penalty (dominant factor)
    rain = 1 - clamp((precip_prob * 0.7 + precip * 30))

    # 3. cloud (sunshine proxy)
    sun = 1 - cloud

    # 4. wind discomfort (gust matters more)
    wind_pen = 1 - clamp((wind / 30) * 0.6 + (gust / 50) * 0.4)

    # 5. visibility (fog / haze)
    vis = clamp(visibility / 10000)

    # 6. weather type bonus/penalty
    # rough open-meteo codes:
    # snow: 70-77, rain: 51-67, thunder: 95+
    if 70 <= weather_code <= 77:
        wx = 0.2 if temp > 0 else 0.8   # snow can be nice in winter
    elif 51 <= weather_code <= 67:
        wx = 0.3
    elif weather_code >= 95:
        wx = 0.1
    else:
        wx = 1.0

    # 7. day weighting (ignore night noise)
    day_weight = 1.0 if is_day == 1 else 0.25

    # final hourly score
    score = (
            0.35 * rain +
            0.30 * sun +
            0.20 * comfort +
            0.10 * wind_pen +
            0.03 * vis +
            0.02 * wx
    )

    return score * day_weight


def day_mood_score(avg):
    # map 0–1 → 1–5
    return round(1 + avg * 4, 2)

def get_descriptor(score):
    if score > 4:
        return "Excellent"
    elif 3 < score < 4:
        return "Good"
    elif 2 < score < 3:
        return "Fine"
    elif 1 < score < 2:
        return "Poor"
    else:
        return "Awful"

def run():
    data = requests.get(URL).json()
    h = data["hourly"]

    times = h["time"]
    days = defaultdict(list)

    for i, t in enumerate(times):
        # extract hour from ISO timestamp
        hour = int(t.split("T")[1].split(":")[0])

        # ignore before 07:00 and after 23:00
        if hour < 7 or hour > 23:
            continue

        day = t.split("T")[0]

        score = hour_score(
            h["apparent_temperature"][i],
            h["precipitation_probability"][i],
            h["precipitation"][i],
            h["cloud_cover"][i] / 100,
            h["wind_speed_10m"][i],
            h["wind_gusts_10m"][i],
            h["visibility"][i],
            h["weather_code"][i],
            h["is_day"][i]
        )

        days[day].append(score)

    results = {}

    for day, scores in days.items():
        if not scores:
            continue
        avg = sum(scores) / len(scores)
        results[day] = get_descriptor(day_mood_score(avg))

    return results


print(run())