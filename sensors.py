"""
Simulated IoT Weather Sensor Module
====================================
Generates realistic weather data for multiple sensor stations.
Each sensor produces: temperature, humidity, pressure, wind speed,
wind direction, rainfall, UV index, and air quality index (AQI).
"""

import math
import random
import time
from datetime import datetime, timedelta


class WeatherSensor:
    """Simulates an IoT weather sensor station."""

    WIND_DIRECTIONS = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
                       'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']

    def __init__(self, sensor_id, name, latitude, longitude, elevation,
                 base_temp=25.0, noise_factor=1.0):
        self.sensor_id = sensor_id
        self.name = name
        self.latitude = latitude
        self.longitude = longitude
        self.elevation = elevation
        self.base_temp = base_temp
        self.noise_factor = noise_factor
        self.is_active = True

        # Internal state for smooth transitions
        self._prev_temp = base_temp
        self._prev_humidity = 60.0
        self._prev_pressure = 1013.25
        self._prev_wind_speed = 5.0
        self._prev_rainfall = 0.0
        self._prev_uv = 3.0
        self._prev_aqi = 50.0

        # Weather event simulation
        self._rain_event = False
        self._rain_intensity = 0.0
        self._storm_event = False

        # History storage
        self.history = []
        self.max_history = 500

        # Thresholds for alerts
        self.thresholds = {
            'temperature': {'min': -10, 'max': 45, 'critical_min': -20, 'critical_max': 50},
            'humidity': {'min': 20, 'max': 90, 'critical_min': 10, 'critical_max': 98},
            'pressure': {'min': 990, 'max': 1030, 'critical_min': 970, 'critical_max': 1050},
            'wind_speed': {'min': 0, 'max': 50, 'critical_min': 0, 'critical_max': 80},
            'rainfall': {'min': 0, 'max': 20, 'critical_min': 0, 'critical_max': 50},
            'uv_index': {'min': 0, 'max': 8, 'critical_min': 0, 'critical_max': 11},
            'aqi': {'min': 0, 'max': 100, 'critical_min': 0, 'critical_max': 200},
        }

    def _get_diurnal_factor(self):
        """Returns a sinusoidal factor based on time of day (peak at 2pm, min at 4am)."""
        now = datetime.now()
        hour = now.hour + now.minute / 60.0
        # Peak at hour 14 (2 PM), trough at hour 2 (2 AM)
        return math.sin((hour - 2) * math.pi / 12)

    def _get_seasonal_factor(self):
        """Returns a factor based on day of year for seasonal variation."""
        day_of_year = datetime.now().timetuple().tm_yday
        # Northern hemisphere: peak in July (day ~182), trough in January
        return math.sin((day_of_year - 80) * 2 * math.pi / 365)

    def _smooth_transition(self, current, target, smoothing=0.3):
        """Smooth transition between values to avoid jumps."""
        return current + (target - current) * smoothing

    def _trigger_weather_events(self):
        """Randomly trigger weather events (rain, storms)."""
        if not self._rain_event and random.random() < 0.02:
            self._rain_event = True
            self._rain_intensity = random.uniform(1, 30)
            if random.random() < 0.3:
                self._storm_event = True
        elif self._rain_event and random.random() < 0.1:
            self._rain_event = False
            self._rain_intensity = 0
            self._storm_event = False

    def generate_reading(self):
        """Generate a single sensor reading with realistic patterns."""
        if not self.is_active:
            return None

        self._trigger_weather_events()
        diurnal = self._get_diurnal_factor()
        seasonal = self._get_seasonal_factor()
        noise = self.noise_factor

        # Temperature: base + diurnal variation + seasonal + elevation effect + noise
        temp_target = (
            self.base_temp
            + diurnal * 8  # ±8°C diurnal swing
            + seasonal * 5  # ±5°C seasonal
            - self.elevation * 0.0065  # lapse rate
            + random.gauss(0, 0.5 * noise)
        )
        if self._rain_event:
            temp_target -= random.uniform(2, 5)
        temperature = self._smooth_transition(self._prev_temp, temp_target)
        self._prev_temp = temperature

        # Humidity: inversely correlated with temperature
        humidity_target = max(15, min(99,
            70 - diurnal * 15
            + (10 if self._rain_event else 0)
            + random.gauss(0, 3 * noise)
        ))
        humidity = self._smooth_transition(self._prev_humidity, humidity_target)
        self._prev_humidity = humidity

        # Pressure: base with slow variations
        pressure_target = (
            1013.25 - self.elevation * 0.12
            + math.sin(time.time() / 3600) * 5
            - (10 if self._storm_event else 0)
            + random.gauss(0, 0.5 * noise)
        )
        pressure = self._smooth_transition(self._prev_pressure, pressure_target, 0.1)
        self._prev_pressure = pressure

        # Wind speed
        wind_target = max(0,
            5 + diurnal * 3
            + (random.uniform(15, 40) if self._storm_event else 0)
            + random.gauss(0, 2 * noise)
        )
        wind_speed = self._smooth_transition(self._prev_wind_speed, wind_target)
        self._prev_wind_speed = wind_speed

        # Wind direction (slowly varying)
        wind_dir_idx = int((time.time() / 60 + self.sensor_id * 37) % 16)
        wind_dir_idx = (wind_dir_idx + random.randint(-1, 1)) % 16
        wind_direction = self.WIND_DIRECTIONS[wind_dir_idx]

        # Rainfall
        if self._rain_event:
            rain_target = self._rain_intensity * random.uniform(0.5, 1.5)
        else:
            rain_target = 0
        rainfall = max(0, self._smooth_transition(self._prev_rainfall, rain_target))
        self._prev_rainfall = rainfall

        # UV Index (only during day, peaks at noon)
        hour = datetime.now().hour
        if 6 <= hour <= 18:
            uv_target = max(0, 6 + diurnal * 5 - (4 if self._rain_event else 0)
                           + random.gauss(0, 0.3 * noise))
        else:
            uv_target = 0
        uv_index = max(0, self._smooth_transition(self._prev_uv, uv_target))
        self._prev_uv = uv_index

        # Air Quality Index
        aqi_target = max(10, min(300,
            50 + (30 if not self._rain_event else -10)
            + random.gauss(0, 10 * noise)
            + (20 if wind_speed < 3 else -10)
        ))
        aqi = self._smooth_transition(self._prev_aqi, aqi_target, 0.15)
        self._prev_aqi = aqi

        reading = {
            'sensor_id': self.sensor_id,
            'sensor_name': self.name,
            'timestamp': datetime.now().isoformat(),
            'epoch': time.time(),
            'location': {
                'latitude': self.latitude,
                'longitude': self.longitude,
                'elevation': self.elevation
            },
            'temperature': round(temperature, 2),
            'humidity': round(humidity, 2),
            'pressure': round(pressure, 2),
            'wind_speed': round(wind_speed, 2),
            'wind_direction': wind_direction,
            'rainfall': round(rainfall, 2),
            'uv_index': round(uv_index, 2),
            'aqi': round(aqi, 1),
            'battery': round(random.uniform(70, 100), 1),
            'signal_strength': round(random.uniform(-80, -30), 1),
            'is_rain_event': self._rain_event,
            'is_storm_event': self._storm_event
        }

        # Store in history
        self.history.append(reading)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

        return reading

    def check_alerts(self, reading):
        """Check reading against thresholds and return alerts."""
        alerts = []
        metrics = ['temperature', 'humidity', 'pressure', 'wind_speed',
                   'rainfall', 'uv_index', 'aqi']

        for metric in metrics:
            value = reading.get(metric, 0)
            thresh = self.thresholds.get(metric, {})

            if value >= thresh.get('critical_max', float('inf')):
                alerts.append({
                    'sensor_id': self.sensor_id,
                    'sensor_name': self.name,
                    'metric': metric,
                    'value': value,
                    'severity': 'critical',
                    'message': f'{metric.replace("_", " ").title()} critically high: {value}',
                    'timestamp': reading['timestamp']
                })
            elif value >= thresh.get('max', float('inf')):
                alerts.append({
                    'sensor_id': self.sensor_id,
                    'sensor_name': self.name,
                    'metric': metric,
                    'value': value,
                    'severity': 'warning',
                    'message': f'{metric.replace("_", " ").title()} high: {value}',
                    'timestamp': reading['timestamp']
                })
            elif value <= thresh.get('critical_min', float('-inf')):
                alerts.append({
                    'sensor_id': self.sensor_id,
                    'sensor_name': self.name,
                    'metric': metric,
                    'value': value,
                    'severity': 'critical',
                    'message': f'{metric.replace("_", " ").title()} critically low: {value}',
                    'timestamp': reading['timestamp']
                })
            elif value <= thresh.get('min', float('-inf')):
                alerts.append({
                    'sensor_id': self.sensor_id,
                    'sensor_name': self.name,
                    'metric': metric,
                    'value': value,
                    'severity': 'warning',
                    'message': f'{metric.replace("_", " ").title()} low: {value}',
                    'timestamp': reading['timestamp']
                })

        return alerts

    def get_info(self):
        """Return sensor metadata."""
        return {
            'sensor_id': self.sensor_id,
            'name': self.name,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'elevation': self.elevation,
            'is_active': self.is_active,
            'base_temp': self.base_temp,
            'thresholds': self.thresholds,
            'latest_reading': self.history[-1] if self.history else None,
            'total_readings': len(self.history)
        }


def create_sensor_network():
    """Create a network of 6 simulated IoT weather sensor stations."""
    sensors = [
        WeatherSensor(1, "Downtown Station", 28.6139, 77.2090, 216,
                      base_temp=28, noise_factor=1.2),
        WeatherSensor(2, "Hilltop Observatory", 28.6500, 77.1700, 320,
                      base_temp=22, noise_factor=0.8),
        WeatherSensor(3, "Riverside Monitor", 28.5800, 77.2500, 198,
                      base_temp=26, noise_factor=1.0),
        WeatherSensor(4, "Airport Terminal", 28.5562, 77.1000, 226,
                      base_temp=30, noise_factor=1.5),
        WeatherSensor(5, "University Campus", 28.6328, 77.2197, 220,
                      base_temp=27, noise_factor=0.9),
        WeatherSensor(6, "Industrial Zone", 28.5900, 77.3100, 210,
                      base_temp=31, noise_factor=1.8),
    ]
    return {s.sensor_id: s for s in sensors}
