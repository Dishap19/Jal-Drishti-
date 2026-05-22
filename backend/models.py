"""
JalDrishti — Database Models
All SQLAlchemy models for Users, WaterBodies, SensorReadings, Alerts, Thresholds.
"""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User model for authentication."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(150), default='')
    role = db.Column(db.String(20), default='user')  # 'admin' or 'user'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class WaterBody(db.Model):
    """Water body locations in Delhi."""
    __tablename__ = 'water_bodies'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    body_type = db.Column(db.String(50), nullable=False)  # River, Lake, Drain, Pond
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, default='')
    image_url = db.Column(db.String(500), default='')

    # Relationships
    readings = db.relationship('SensorReading', backref='water_body', lazy='dynamic',
                               order_by='SensorReading.timestamp.desc()')
    alerts = db.relationship('Alert', backref='water_body', lazy='dynamic',
                             order_by='Alert.created_at.desc()')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'body_type': self.body_type,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'description': self.description,
            'image_url': self.image_url
        }


class SensorReading(db.Model):
    """Individual sensor readings from a water body."""
    __tablename__ = 'sensor_readings'

    id = db.Column(db.Integer, primary_key=True)
    water_body_id = db.Column(db.Integer, db.ForeignKey('water_bodies.id'), nullable=False, index=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    # Water quality parameters
    ph = db.Column(db.Float)
    dissolved_oxygen = db.Column(db.Float)  # mg/L
    bod = db.Column(db.Float)              # mg/L
    temperature = db.Column(db.Float)      # °C
    turbidity = db.Column(db.Float)        # NTU
    tds = db.Column(db.Float)             # mg/L
    conductivity = db.Column(db.Float)     # µS/cm

    def to_dict(self):
        return {
            'id': self.id,
            'water_body_id': self.water_body_id,
            'water_body_name': self.water_body.name if self.water_body else None,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'ph': round(self.ph, 2) if self.ph is not None else None,
            'dissolved_oxygen': round(self.dissolved_oxygen, 2) if self.dissolved_oxygen is not None else None,
            'bod': round(self.bod, 2) if self.bod is not None else None,
            'temperature': round(self.temperature, 2) if self.temperature is not None else None,
            'turbidity': round(self.turbidity, 2) if self.turbidity is not None else None,
            'tds': round(self.tds, 2) if self.tds is not None else None,
            'conductivity': round(self.conductivity, 2) if self.conductivity is not None else None
        }


class Alert(db.Model):
    """Alerts generated when sensor readings breach thresholds."""
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True)
    water_body_id = db.Column(db.Integer, db.ForeignKey('water_bodies.id'), nullable=False, index=True)
    sensor_reading_id = db.Column(db.Integer, db.ForeignKey('sensor_readings.id'), nullable=True)
    parameter = db.Column(db.String(50), nullable=False)  # e.g. 'ph', 'dissolved_oxygen'
    value = db.Column(db.Float, nullable=False)
    threshold_breached = db.Column(db.String(200), default='')
    severity = db.Column(db.String(20), nullable=False)  # 'warning' or 'critical'
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'water_body_id': self.water_body_id,
            'water_body_name': self.water_body.name if self.water_body else None,
            'sensor_reading_id': self.sensor_reading_id,
            'parameter': self.parameter,
            'value': round(self.value, 2),
            'threshold_breached': self.threshold_breached,
            'severity': self.severity,
            'message': self.message,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class ThresholdConfig(db.Model):
    """Threshold configuration for water quality parameters (CPCB/BIS standards)."""
    __tablename__ = 'threshold_configs'

    id = db.Column(db.Integer, primary_key=True)
    parameter = db.Column(db.String(50), unique=True, nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(20), default='')
    min_safe = db.Column(db.Float)
    max_safe = db.Column(db.Float)
    critical_low = db.Column(db.Float)
    critical_high = db.Column(db.Float)

    def to_dict(self):
        return {
            'id': self.id,
            'parameter': self.parameter,
            'display_name': self.display_name,
            'unit': self.unit,
            'min_safe': self.min_safe,
            'max_safe': self.max_safe,
            'critical_low': self.critical_low,
            'critical_high': self.critical_high
        }
