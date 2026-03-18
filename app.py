"""
IoT Weather Monitoring System - Flask Application
===================================================
Real-time weather monitoring with simulated IoT sensors,
data aggregation algorithms, and WebSocket streaming.
"""

import random
import math
import time
import threading
from datetime import datetime, timedelta

from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
from flask_cors import CORS

from sensors import create_sensor_network
from aggregation import DataAggregator
from alerts import AlertManager

# ── App Setup ──────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = 'weather-iot-secret-2024'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# ── Core Services ──────────────────────────────────────────
sensors = create_sensor_network()
aggregator = DataAggregator()
alert_manager = AlertManager()

# ── State ──────────────────────────────────────────────────
is_streaming = True
update_interval = 2  # seconds


# ═══════════════════════════════════════════════════════════
# Background Sensor Simulation Thread
# ═══════════════════════════════════════════════════════════

def sensor_simulation_loop():
    """Background thread that generates sensor readings."""
    while True:
        if is_streaming:
            for sensor_id, sensor in sensors.items():
                if not sensor.is_active:
                    continue

                reading = sensor.generate_reading()
                if reading is None:
                    continue

                # Feed into aggregation engine
                aggregator.add_reading(sensor_id, reading)

                # Check for alerts
                new_alerts, cleared_alerts = alert_manager.process_reading(
                    sensor, reading
                )

                # Emit real-time update via WebSocket
                socketio.emit('sensor_update', reading)

                # Emit any new alerts
                for alert in new_alerts:
                    socketio.emit('alert_triggered', alert)

                for alert in cleared_alerts:
                    socketio.emit('alert_cleared', alert)

        socketio.sleep(update_interval)


# ═══════════════════════════════════════════════════════════
# Page Routes
# ═══════════════════════════════════════════════════════════

@app.route('/')
def index():
    """Serve the main dashboard."""
    return render_template('index.html')


# ═══════════════════════════════════════════════════════════
# REST API Endpoints
# ═══════════════════════════════════════════════════════════

@app.route('/api/sensors', methods=['GET'])
def get_sensors():
    """Get all sensor stations and their latest readings."""
    result = []
    for sensor_id, sensor in sensors.items():
        info = sensor.get_info()
        result.append(info)
    return jsonify({'sensors': result, 'count': len(result)})


@app.route('/api/sensor/<int:sensor_id>', methods=['GET'])
def get_sensor(sensor_id):
    """Get a specific sensor's current data."""
    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404
    return jsonify(sensor.get_info())


@app.route('/api/sensor/<int:sensor_id>/history', methods=['GET'])
def get_sensor_history(sensor_id):
    """Get historical readings for a sensor."""
    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404

    limit = request.args.get('limit', 100, type=int)
    limit = min(limit, 500)
    history = sensor.history[-limit:]

    return jsonify({
        'sensor_id': sensor_id,
        'sensor_name': sensor.name,
        'readings': history,
        'count': len(history)
    })


@app.route('/api/aggregated', methods=['GET'])
def get_aggregated_data():
    """Get aggregated data for a sensor using specified algorithm."""
    sensor_id = request.args.get('sensor_id', 1, type=int)
    algorithm = request.args.get('algorithm', 'sma')
    metric = request.args.get('metric', None)
    window = request.args.get('window', 10, type=int)
    alpha = request.args.get('alpha', 0.3, type=float)

    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404

    if metric:
        result = aggregator.aggregate(sensor_id, metric, algorithm, window, alpha)
        return jsonify(result if result else {'error': 'No data'})
    else:
        results = aggregator.aggregate_all_metrics(sensor_id, algorithm, window, alpha)
        return jsonify({
            'sensor_id': sensor_id,
            'algorithm': algorithm,
            'window': window,
            'metrics': results
        })


@app.route('/api/compare', methods=['GET'])
def compare_algorithms():
    """Compare all algorithms for a specific sensor and metric."""
    sensor_id = request.args.get('sensor_id', 1, type=int)
    metric = request.args.get('metric', 'temperature')
    window = request.args.get('window', 10, type=int)
    alpha = request.args.get('alpha', 0.3, type=float)

    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404

    results = aggregator.compare_algorithms(sensor_id, metric, window, alpha)
    return jsonify({
        'sensor_id': sensor_id,
        'metric': metric,
        'comparisons': results
    })


@app.route('/api/trend', methods=['GET'])
def get_trend():
    """Get trend analysis for a metric."""
    sensor_id = request.args.get('sensor_id', 1, type=int)
    metric = request.args.get('metric', 'temperature')
    window = request.args.get('window', 20, type=int)

    result = aggregator.get_trend(sensor_id, metric, window)
    return jsonify(result)


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Get comprehensive statistics for a metric."""
    sensor_id = request.args.get('sensor_id', 1, type=int)
    metric = request.args.get('metric', 'temperature')

    result = aggregator.get_statistics(sensor_id, metric)
    return jsonify(result if result else {'error': 'No data available'})


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get active alerts."""
    sensor_id = request.args.get('sensor_id', None, type=int)
    severity = request.args.get('severity', None)

    alerts = alert_manager.get_active_alerts(sensor_id, severity)
    summary = alert_manager.get_alert_summary()

    return jsonify({
        'active_alerts': alerts,
        'summary': summary
    })


@app.route('/api/alerts/history', methods=['GET'])
def get_alert_history():
    """Get alert history."""
    limit = request.args.get('limit', 50, type=int)
    history = alert_manager.get_alert_history(limit)
    return jsonify({'history': history, 'count': len(history)})


@app.route('/api/alerts/<alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert(alert_id):
    """Acknowledge an alert."""
    success = alert_manager.acknowledge_alert(alert_id)
    return jsonify({'success': success})


@app.route('/api/forecast', methods=['GET'])
def get_forecast():
    """Generate a simulated 7-day weather forecast."""
    sensor_id = request.args.get('sensor_id', 1, type=int)
    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404

    forecast = []
    base_temp = sensor.base_temp

    conditions_list = [
        {'icon': '☀️', 'label': 'Sunny', 'rain_chance': 5},
        {'icon': '⛅', 'label': 'Partly Cloudy', 'rain_chance': 20},
        {'icon': '☁️', 'label': 'Cloudy', 'rain_chance': 40},
        {'icon': '🌧️', 'label': 'Rainy', 'rain_chance': 80},
        {'icon': '⛈️', 'label': 'Thunderstorm', 'rain_chance': 90},
        {'icon': '🌤️', 'label': 'Mostly Sunny', 'rain_chance': 10},
    ]

    for day in range(7):
        date = datetime.now() + timedelta(days=day)
        temp_variation = random.gauss(0, 3)
        condition = random.choice(conditions_list)

        high_temp = base_temp + random.uniform(2, 8) + temp_variation
        low_temp = base_temp - random.uniform(2, 6) + temp_variation

        forecast.append({
            'date': date.strftime('%Y-%m-%d'),
            'day_name': date.strftime('%A'),
            'high': round(high_temp, 1),
            'low': round(low_temp, 1),
            'humidity': round(random.uniform(40, 85), 1),
            'wind_speed': round(random.uniform(2, 25), 1),
            'rain_chance': condition['rain_chance'] + random.randint(-10, 10),
            'condition': condition['label'],
            'icon': condition['icon'],
            'uv_index': round(random.uniform(1, 11), 1),
        })

    return jsonify({
        'sensor_id': sensor_id,
        'sensor_name': sensor.name,
        'forecast': forecast
    })


@app.route('/api/sensor/<int:sensor_id>/config', methods=['POST'])
def configure_sensor(sensor_id):
    """Update sensor configuration (thresholds)."""
    sensor = sensors.get(sensor_id)
    if not sensor:
        return jsonify({'error': 'Sensor not found'}), 404

    data = request.get_json()

    if 'thresholds' in data:
        for metric, values in data['thresholds'].items():
            if metric in sensor.thresholds:
                sensor.thresholds[metric].update(values)

    if 'is_active' in data:
        sensor.is_active = data['is_active']

    return jsonify({'success': True, 'sensor': sensor.get_info()})


@app.route('/api/stream/toggle', methods=['POST'])
def toggle_streaming():
    """Toggle the sensor data stream on/off."""
    global is_streaming
    is_streaming = not is_streaming
    return jsonify({'streaming': is_streaming})


@app.route('/api/stream/interval', methods=['POST'])
def set_interval():
    """Set the sensor update interval."""
    global update_interval
    data = request.get_json()
    if data and 'interval' in data:
        update_interval = max(1, min(30, data['interval']))
    return jsonify({'interval': update_interval})


# ═══════════════════════════════════════════════════════════
# WebSocket Events
# ═══════════════════════════════════════════════════════════

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    print(f"[WebSocket] Client connected")
    # Send initial data snapshot
    for sensor_id, sensor in sensors.items():
        if sensor.history:
            socketio.emit('sensor_update', sensor.history[-1])

    summary = alert_manager.get_alert_summary()
    socketio.emit('alert_summary', summary)


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    print(f"[WebSocket] Client disconnected")


@socketio.on('request_history')
def handle_history_request(data):
    """Handle request for sensor history."""
    sensor_id = data.get('sensor_id', 1)
    limit = data.get('limit', 50)

    sensor = sensors.get(sensor_id)
    if sensor:
        history = sensor.history[-limit:]
        socketio.emit('history_data', {
            'sensor_id': sensor_id,
            'readings': history
        })


# ═══════════════════════════════════════════════════════════
# Main Entry Point
# ═══════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("=" * 60)
    print("  IoT Weather Monitoring System")
    print("  Real-Time Data Visualization Dashboard")
    print("=" * 60)
    print(f"  Sensors Active: {len(sensors)}")
    print(f"  Update Interval: {update_interval}s")
    print(f"  Dashboard: http://localhost:5000")
    print("=" * 60)

    # Start background sensor simulation
    socketio.start_background_task(sensor_simulation_loop)

    # Run the server
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)
