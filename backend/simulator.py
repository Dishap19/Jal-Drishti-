"""
JalDrishti — Sensor Data Simulator
Generates realistic water quality data for Delhi water bodies.
Each water body has a unique "health profile" with occasional anomalies.
"""

import math
import random
import threading
import time
from datetime import datetime, timezone


# Health profiles for each water body (baseline values)
# More polluted bodies have worse baselines
WATER_BODY_PROFILES = {
    'Yamuna River (ITO Bridge)': {
        'ph': (7.2, 0.4), 'dissolved_oxygen': (3.5, 1.0), 'bod': (8.0, 2.0),
        'temperature': (25.0, 3.0), 'turbidity': (12.0, 3.0), 'tds': (650, 100),
        'conductivity': (900, 150), 'anomaly_chance': 0.08
    },
    'Yamuna River (Wazirabad)': {
        'ph': (7.5, 0.3), 'dissolved_oxygen': (5.5, 1.2), 'bod': (4.0, 1.5),
        'temperature': (24.0, 3.0), 'turbidity': (7.0, 2.0), 'tds': (400, 80),
        'conductivity': (600, 100), 'anomaly_chance': 0.05
    },
    'Hauz Khas Lake': {
        'ph': (7.8, 0.3), 'dissolved_oxygen': (6.5, 1.0), 'bod': (2.5, 0.8),
        'temperature': (23.0, 2.5), 'turbidity': (4.0, 1.5), 'tds': (300, 60),
        'conductivity': (450, 80), 'anomaly_chance': 0.03
    },
    'Sanjay Lake': {
        'ph': (7.3, 0.4), 'dissolved_oxygen': (5.0, 1.5), 'bod': (5.0, 1.5),
        'temperature': (24.5, 3.0), 'turbidity': (8.0, 2.5), 'tds': (450, 90),
        'conductivity': (650, 120), 'anomaly_chance': 0.06
    },
    'Bhalswa Lake': {
        'ph': (6.8, 0.5), 'dissolved_oxygen': (4.0, 1.2), 'bod': (7.0, 2.0),
        'temperature': (25.5, 3.0), 'turbidity': (15.0, 4.0), 'tds': (700, 120),
        'conductivity': (1000, 200), 'anomaly_chance': 0.10
    },
    'Najafgarh Drain': {
        'ph': (6.5, 0.6), 'dissolved_oxygen': (2.5, 0.8), 'bod': (12.0, 3.0),
        'temperature': (26.0, 3.0), 'turbidity': (20.0, 5.0), 'tds': (900, 150),
        'conductivity': (1300, 250), 'anomaly_chance': 0.12
    },
    'Naini Lake': {
        'ph': (7.6, 0.3), 'dissolved_oxygen': (7.0, 1.0), 'bod': (2.0, 0.6),
        'temperature': (22.0, 2.0), 'turbidity': (3.0, 1.0), 'tds': (250, 50),
        'conductivity': (380, 60), 'anomaly_chance': 0.02
    },
    'Sultanpur Lake': {
        'ph': (8.0, 0.3), 'dissolved_oxygen': (7.5, 0.8), 'bod': (1.5, 0.5),
        'temperature': (22.5, 2.5), 'turbidity': (2.5, 0.8), 'tds': (220, 40),
        'conductivity': (350, 50), 'anomaly_chance': 0.02
    }
}

# Threshold configs for alert checking
THRESHOLDS = {
    'ph': {'min_safe': 6.5, 'max_safe': 8.5, 'critical_low': 5.0, 'critical_high': 9.5},
    'dissolved_oxygen': {'min_safe': 5.0, 'max_safe': 14.0, 'critical_low': 3.0, 'critical_high': None},
    'bod': {'min_safe': 0, 'max_safe': 3.0, 'critical_low': None, 'critical_high': 6.0},
    'temperature': {'min_safe': 10.0, 'max_safe': 35.0, 'critical_low': 5.0, 'critical_high': 40.0},
    'turbidity': {'min_safe': 0, 'max_safe': 5.0, 'critical_low': None, 'critical_high': 10.0},
    'tds': {'min_safe': 0, 'max_safe': 500, 'critical_low': None, 'critical_high': 1000},
    'conductivity': {'min_safe': 0, 'max_safe': 800, 'critical_low': None, 'critical_high': 1500}
}

PARAM_DISPLAY = {
    'ph': ('pH', ''),
    'dissolved_oxygen': ('Dissolved Oxygen', 'mg/L'),
    'bod': ('BOD', 'mg/L'),
    'temperature': ('Temperature', '°C'),
    'turbidity': ('Turbidity', 'NTU'),
    'tds': ('TDS', 'mg/L'),
    'conductivity': ('Conductivity', 'µS/cm')
}


def _generate_value(base, spread, t, anomaly=False):
    """Generate a realistic sensor value with smooth oscillation."""
    # Smooth oscillation using sine waves at different frequencies
    osc = (math.sin(t * 0.1) * 0.3 + math.sin(t * 0.037) * 0.2 +
           math.sin(t * 0.0071) * 0.15)
    noise = random.gauss(0, spread * 0.3)
    value = base + osc * spread + noise

    if anomaly:
        # Push value significantly outside normal range
        direction = random.choice([-1, 1])
        value = base + direction * spread * random.uniform(2.5, 4.0)

    return max(0, value)


def generate_reading(water_body_name, tick):
    """Generate a single sensor reading for a water body."""
    profile = WATER_BODY_PROFILES.get(water_body_name)
    if not profile:
        return None

    is_anomaly = random.random() < profile['anomaly_chance']
    # Pick one random parameter for anomaly if triggered
    anomaly_param = random.choice(list(PARAM_DISPLAY.keys())) if is_anomaly else None

    reading = {}
    for param in ['ph', 'dissolved_oxygen', 'bod', 'temperature', 'turbidity', 'tds', 'conductivity']:
        base, spread = profile[param]
        anomaly = (param == anomaly_param)
        reading[param] = round(_generate_value(base, spread, tick, anomaly), 2)

    # Ensure pH stays in valid physical range
    reading['ph'] = max(0, min(14, reading['ph']))
    # Ensure non-negative for all
    for k in reading:
        reading[k] = max(0, reading[k])

    return reading


def check_thresholds(reading, water_body_name):
    """Check a reading against thresholds and return alerts."""
    alerts = []
    for param, config in THRESHOLDS.items():
        value = reading.get(param)
        if value is None:
            continue

        display_name, unit = PARAM_DISPLAY[param]
        severity = None
        message = None

        # Check critical thresholds first
        if config.get('critical_low') is not None and value < config['critical_low']:
            severity = 'critical'
            message = f"🚨 CRITICAL: {display_name} at {value}{unit} in {water_body_name} — critically below {config['critical_low']}{unit}"
        elif config.get('critical_high') is not None and value > config['critical_high']:
            severity = 'critical'
            message = f"🚨 CRITICAL: {display_name} at {value}{unit} in {water_body_name} — critically above {config['critical_high']}{unit}"
        # Check warning thresholds
        elif config.get('min_safe') is not None and value < config['min_safe']:
            severity = 'warning'
            message = f"⚠️ WARNING: {display_name} at {value}{unit} in {water_body_name} — below safe minimum {config['min_safe']}{unit}"
        elif config.get('max_safe') is not None and value > config['max_safe']:
            severity = 'warning'
            message = f"⚠️ WARNING: {display_name} at {value}{unit} in {water_body_name} — above safe maximum {config['max_safe']}{unit}"

        if severity:
            alerts.append({
                'parameter': param,
                'value': value,
                'severity': severity,
                'message': message,
                'threshold_breached': f"Safe: {config.get('min_safe', 'N/A')}-{config.get('max_safe', 'N/A')}"
            })

    return alerts


class SensorSimulator:
    """Background thread that generates sensor data periodically."""

    def __init__(self, app, interval=5):
        self.app = app
        self.interval = interval
        self.tick = 0
        self._running = False
        self._thread = None
        self.latest_readings = {}  # Cache for SSE
        self.latest_alerts = []

    def start(self):
        """Start the simulator in a background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        print(f"🌊 Sensor simulator started (interval: {self.interval}s)")

    def stop(self):
        """Stop the simulator."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=10)
        print("🛑 Sensor simulator stopped")

    def _run(self):
        """Main simulation loop."""
        from models import db, WaterBody, SensorReading, Alert

        with self.app.app_context():
            water_bodies = WaterBody.query.all()
            if not water_bodies:
                print("⚠️ No water bodies in database. Run seed.py first!")
                return

            while self._running:
                try:
                    self.tick += 1
                    batch_readings = []
                    batch_alerts = []

                    for wb in water_bodies:
                        reading_data = generate_reading(wb.name, self.tick)
                        if not reading_data:
                            continue

                        # Create sensor reading record
                        sr = SensorReading(
                            water_body_id=wb.id,
                            timestamp=datetime.now(timezone.utc),
                            **reading_data
                        )
                        db.session.add(sr)
                        db.session.flush()  # Get sr.id

                        # Cache latest reading
                        self.latest_readings[wb.id] = {
                            **reading_data,
                            'water_body_id': wb.id,
                            'water_body_name': wb.name,
                            'timestamp': sr.timestamp.isoformat(),
                            'reading_id': sr.id
                        }

                        # Check thresholds
                        alerts = check_thresholds(reading_data, wb.name)
                        for alert_data in alerts:
                            alert = Alert(
                                water_body_id=wb.id,
                                sensor_reading_id=sr.id,
                                parameter=alert_data['parameter'],
                                value=alert_data['value'],
                                threshold_breached=alert_data['threshold_breached'],
                                severity=alert_data['severity'],
                                message=alert_data['message']
                            )
                            db.session.add(alert)
                            batch_alerts.append(alert_data)

                    db.session.commit()
                    self.latest_alerts = batch_alerts

                except Exception as e:
                    db.session.rollback()
                    print(f"❌ Simulator error: {e}")

                time.sleep(self.interval)
