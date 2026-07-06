class WeatherPacket:
    def __init__(self, ts, humidity, temperature, precipitation, cloud_cover, visibility, wind_speed):
        self.ts = ts
