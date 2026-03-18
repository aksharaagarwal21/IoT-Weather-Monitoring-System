"""
Weather Alert System
====================
Manages threshold-based alerts with severity levels,
alert history, and auto-clearing when conditions normalize.
"""

from datetime import datetime
from collections import defaultdict


class AlertManager:
    """Manages weather alerts based on sensor thresholds."""

    SEVERITY_PRIORITY = {'info': 0, 'warning': 1, 'critical': 2}

    def __init__(self):
        self.active_alerts = {}  # key: (sensor_id, metric) -> alert
        self.alert_history = []
        self.max_history = 200

    def process_reading(self, sensor, reading):
        """Process a sensor reading and generate/clear alerts."""
        new_alerts = []
        cleared_alerts = []
        alerts_from_sensor = sensor.check_alerts(reading)

        # Track which (sensor_id, metric) pairs have new alerts
        current_alert_keys = set()

        for alert in alerts_from_sensor:
            key = (alert['sensor_id'], alert['metric'])
            current_alert_keys.add(key)

            # Check if this is a new alert or severity changed
            existing = self.active_alerts.get(key)
            if existing is None or existing['severity'] != alert['severity']:
                alert['id'] = f"ALT-{len(self.alert_history) + 1:04d}"
                alert['created_at'] = datetime.now().isoformat()
                alert['acknowledged'] = False
                self.active_alerts[key] = alert
                new_alerts.append(alert)

                # Add to history
                self.alert_history.append(alert)
                if len(self.alert_history) > self.max_history:
                    self.alert_history = self.alert_history[-self.max_history:]

        # Clear alerts that are no longer active for this sensor
        keys_to_remove = []
        for key in list(self.active_alerts.keys()):
            if key[0] == reading['sensor_id'] and key not in current_alert_keys:
                cleared = self.active_alerts[key].copy()
                cleared['cleared_at'] = datetime.now().isoformat()
                cleared['status'] = 'cleared'
                cleared_alerts.append(cleared)
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self.active_alerts[key]

        return new_alerts, cleared_alerts

    def get_active_alerts(self, sensor_id=None, severity=None):
        """Get all active alerts, optionally filtered."""
        alerts = list(self.active_alerts.values())

        if sensor_id is not None:
            alerts = [a for a in alerts if a['sensor_id'] == sensor_id]

        if severity is not None:
            alerts = [a for a in alerts if a['severity'] == severity]

        # Sort by severity (critical first)
        alerts.sort(
            key=lambda a: self.SEVERITY_PRIORITY.get(a['severity'], 0),
            reverse=True
        )

        return alerts

    def get_alert_history(self, limit=50):
        """Get recent alert history."""
        return self.alert_history[-limit:][::-1]

    def acknowledge_alert(self, alert_id):
        """Acknowledge an alert."""
        for key, alert in self.active_alerts.items():
            if alert.get('id') == alert_id:
                alert['acknowledged'] = True
                return True
        return False

    def get_alert_summary(self):
        """Get a summary of current alert status."""
        active = list(self.active_alerts.values())
        return {
            'total_active': len(active),
            'critical': len([a for a in active if a['severity'] == 'critical']),
            'warning': len([a for a in active if a['severity'] == 'warning']),
            'info': len([a for a in active if a['severity'] == 'info']),
            'unacknowledged': len([a for a in active if not a.get('acknowledged')]),
            'total_historical': len(self.alert_history),
        }
