"""
Data Aggregation Algorithm Engine
==================================
Implements multiple aggregation algorithms for processing
IoT sensor data streams in real-time.

Algorithms:
- Simple Moving Average (SMA)
- Exponential Moving Average (EMA)
- Weighted Moving Average (WMA)
- Median Filter
- Min/Max Envelope Tracking
"""

import statistics
from collections import defaultdict


class DataAggregator:
    """Processes sensor data using various aggregation algorithms."""

    METRICS = ['temperature', 'humidity', 'pressure', 'wind_speed',
               'rainfall', 'uv_index', 'aqi']

    def __init__(self):
        self._buffers = defaultdict(lambda: defaultdict(list))
        self._ema_state = defaultdict(lambda: defaultdict(lambda: None))

    def add_reading(self, sensor_id, reading):
        """Add a new reading to the aggregation buffer."""
        for metric in self.METRICS:
            if metric in reading:
                self._buffers[sensor_id][metric].append(reading[metric])
                # Keep buffer manageable
                if len(self._buffers[sensor_id][metric]) > 200:
                    self._buffers[sensor_id][metric] = \
                        self._buffers[sensor_id][metric][-200:]

    def simple_moving_average(self, sensor_id, metric, window=10):
        """
        Simple Moving Average (SMA)
        
        Formula: SMA = (1/n) * Σ(x_i) for i = t-n+1 to t
        
        Smooths data by averaging the last 'window' readings.
        Good for removing short-term fluctuations.
        """
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        window = min(window, len(data))
        window_data = data[-window:]
        return {
            'algorithm': 'SMA',
            'metric': metric,
            'sensor_id': sensor_id,
            'value': round(sum(window_data) / len(window_data), 3),
            'window_size': window,
            'data_points': len(window_data),
            'std_dev': round(statistics.stdev(window_data), 3) if len(window_data) > 1 else 0,
            'min': round(min(window_data), 3),
            'max': round(max(window_data), 3),
        }

    def exponential_moving_average(self, sensor_id, metric, alpha=0.3):
        """
        Exponential Moving Average (EMA)
        
        Formula: EMA_t = α * x_t + (1 - α) * EMA_(t-1)
        
        Gives exponentially decreasing weight to older readings.
        α (alpha) controls responsiveness: higher α = more responsive.
        """
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        key = f"{sensor_id}_{metric}"
        ema = self._ema_state[sensor_id][metric]

        if ema is None:
            ema = data[0]

        # Process all unprocessed data points
        for value in data:
            ema = alpha * value + (1 - alpha) * ema

        self._ema_state[sensor_id][metric] = ema

        return {
            'algorithm': 'EMA',
            'metric': metric,
            'sensor_id': sensor_id,
            'value': round(ema, 3),
            'alpha': alpha,
            'data_points': len(data),
            'latest_raw': round(data[-1], 3),
            'deviation': round(abs(data[-1] - ema), 3),
        }

    def weighted_moving_average(self, sensor_id, metric, window=10):
        """
        Weighted Moving Average (WMA)
        
        Formula: WMA = Σ(w_i * x_i) / Σ(w_i), where w_i = i (linearly increasing)
        
        Recent readings are weighted more heavily (linear weights).
        Better than SMA at tracking trends.
        """
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        window = min(window, len(data))
        window_data = data[-window:]

        # Linear weights: 1, 2, 3, ..., n
        weights = list(range(1, len(window_data) + 1))
        weighted_sum = sum(w * v for w, v in zip(weights, window_data))
        weight_total = sum(weights)

        return {
            'algorithm': 'WMA',
            'metric': metric,
            'sensor_id': sensor_id,
            'value': round(weighted_sum / weight_total, 3),
            'window_size': window,
            'data_points': len(window_data),
            'weights': weights,
            'latest_raw': round(window_data[-1], 3),
        }

    def median_filter(self, sensor_id, metric, window=10):
        """
        Median Filter
        
        Returns the median value from the last 'window' readings.
        Robust against outliers and noise spikes.
        """
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        window = min(window, len(data))
        window_data = data[-window:]

        return {
            'algorithm': 'Median',
            'metric': metric,
            'sensor_id': sensor_id,
            'value': round(statistics.median(window_data), 3),
            'window_size': window,
            'data_points': len(window_data),
            'min': round(min(window_data), 3),
            'max': round(max(window_data), 3),
            'range': round(max(window_data) - min(window_data), 3),
        }

    def min_max_envelope(self, sensor_id, metric, window=10):
        """
        Min/Max Envelope Tracking
        
        Tracks the min and max bounds of the data within the window.
        Useful for detecting range and volatility.
        """
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        window = min(window, len(data))
        window_data = data[-window:]

        return {
            'algorithm': 'MinMax',
            'metric': metric,
            'sensor_id': sensor_id,
            'min_value': round(min(window_data), 3),
            'max_value': round(max(window_data), 3),
            'midpoint': round((min(window_data) + max(window_data)) / 2, 3),
            'range': round(max(window_data) - min(window_data), 3),
            'window_size': window,
            'data_points': len(window_data),
        }

    def aggregate(self, sensor_id, metric, algorithm='sma', window=10, alpha=0.3):
        """Run a specific aggregation algorithm."""
        algorithms = {
            'sma': lambda: self.simple_moving_average(sensor_id, metric, window),
            'ema': lambda: self.exponential_moving_average(sensor_id, metric, alpha),
            'wma': lambda: self.weighted_moving_average(sensor_id, metric, window),
            'median': lambda: self.median_filter(sensor_id, metric, window),
            'minmax': lambda: self.min_max_envelope(sensor_id, metric, window),
        }

        algo_func = algorithms.get(algorithm.lower())
        if algo_func is None:
            return {'error': f'Unknown algorithm: {algorithm}'}

        return algo_func()

    def aggregate_all_metrics(self, sensor_id, algorithm='sma', window=10, alpha=0.3):
        """Run aggregation on all metrics for a sensor."""
        results = {}
        for metric in self.METRICS:
            result = self.aggregate(sensor_id, metric, algorithm, window, alpha)
            if result:
                results[metric] = result
        return results

    def compare_algorithms(self, sensor_id, metric, window=10, alpha=0.3):
        """Compare all aggregation algorithms for a given metric."""
        return {
            'sma': self.simple_moving_average(sensor_id, metric, window),
            'ema': self.exponential_moving_average(sensor_id, metric, alpha),
            'wma': self.weighted_moving_average(sensor_id, metric, window),
            'median': self.median_filter(sensor_id, metric, window),
            'minmax': self.min_max_envelope(sensor_id, metric, window),
        }

    def get_trend(self, sensor_id, metric, window=20):
        """Analyze the trend of a metric (rising, falling, stable)."""
        data = self._buffers[sensor_id].get(metric, [])
        if len(data) < 3:
            return {'trend': 'insufficient_data', 'slope': 0}

        window = min(window, len(data))
        window_data = data[-window:]

        # Simple linear regression slope
        n = len(window_data)
        x_mean = (n - 1) / 2
        y_mean = sum(window_data) / n
        numerator = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(window_data))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        slope = numerator / denominator if denominator != 0 else 0

        if slope > 0.1:
            trend = 'rising'
        elif slope < -0.1:
            trend = 'falling'
        else:
            trend = 'stable'

        return {
            'sensor_id': sensor_id,
            'metric': metric,
            'trend': trend,
            'slope': round(slope, 4),
            'data_points': n,
            'current': round(window_data[-1], 3),
            'start': round(window_data[0], 3),
            'change': round(window_data[-1] - window_data[0], 3),
        }

    def get_statistics(self, sensor_id, metric):
        """Get comprehensive statistics for a metric."""
        data = self._buffers[sensor_id].get(metric, [])
        if not data:
            return None

        return {
            'sensor_id': sensor_id,
            'metric': metric,
            'count': len(data),
            'mean': round(statistics.mean(data), 3),
            'median': round(statistics.median(data), 3),
            'stdev': round(statistics.stdev(data), 3) if len(data) > 1 else 0,
            'variance': round(statistics.variance(data), 3) if len(data) > 1 else 0,
            'min': round(min(data), 3),
            'max': round(max(data), 3),
            'range': round(max(data) - min(data), 3),
            'latest': round(data[-1], 3),
        }
