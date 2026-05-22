"""
JalDrishti — Database Seed Script
Seeds Delhi water bodies, default admin user, threshold configs,
and 24 hours of historical data for demo purposes.
"""

import os
import sys
import random
import math
from datetime import datetime, timedelta, timezone

# Add backend dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bcrypt
from app import create_app
from models import db, User, WaterBody, SensorReading, Alert, ThresholdConfig
from simulator import generate_reading, check_thresholds

app = create_app()


def seed_database():
    with app.app_context():
        print("🌱 Seeding JalDrishti database...")

        # Clear existing data
        Alert.query.delete()
        SensorReading.query.delete()
        ThresholdConfig.query.delete()
        WaterBody.query.delete()
        User.query.delete()
        db.session.commit()

        # 1. Create default admin user
        print("   👤 Creating admin user...")
        password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        admin = User(
            username='admin',
            email='admin@jaldrishti.in',
            password_hash=password_hash,
            full_name='System Administrator',
            role='admin'
        )
        db.session.add(admin)

        # Demo user
        demo_hash = bcrypt.hashpw('demo123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        demo = User(
            username='demo',
            email='demo@jaldrishti.in',
            password_hash=demo_hash,
            full_name='Demo User',
            role='user'
        )
        db.session.add(demo)

        # 2. Create Delhi water bodies
        print("   🗺️  Creating Delhi water bodies...")
        water_bodies_data = [
            {
                'name': 'Yamuna River (ITO Bridge)',
                'body_type': 'River',
                'latitude': 28.6280,
                'longitude': 77.2500,
                'description': 'Major monitoring point on Yamuna River near ITO Bridge, Central Delhi. One of the most polluted stretches.'
            },
            {
                'name': 'Yamuna River (Wazirabad)',
                'body_type': 'River',
                'latitude': 28.7041,
                'longitude': 77.2273,
                'description': 'Yamuna entry point into Delhi near Wazirabad Barrage. Water quality relatively better than downstream.'
            },
            {
                'name': 'Hauz Khas Lake',
                'body_type': 'Lake',
                'latitude': 28.5494,
                'longitude': 77.2001,
                'description': 'Historic lake in Hauz Khas Village, South Delhi. Revival efforts have improved water quality.'
            },
            {
                'name': 'Sanjay Lake',
                'body_type': 'Lake',
                'latitude': 28.6127,
                'longitude': 77.3080,
                'description': 'Artificial lake in Trilokpuri, East Delhi. Popular recreational area with moderate water quality.'
            },
            {
                'name': 'Bhalswa Lake',
                'body_type': 'Lake',
                'latitude': 28.7357,
                'longitude': 77.1632,
                'description': 'Lake near Bhalswa landfill in North Delhi. Severely impacted by leachate from adjacent waste dump.'
            },
            {
                'name': 'Najafgarh Drain',
                'body_type': 'Drain',
                'latitude': 28.5706,
                'longitude': 77.0195,
                'description': 'Largest drain in Delhi carrying industrial and domestic waste. Major contributor to Yamuna pollution.'
            },
            {
                'name': 'Naini Lake',
                'body_type': 'Lake',
                'latitude': 28.6300,
                'longitude': 77.2200,
                'description': 'Small urban lake in Central Delhi. Undergoing restoration under Delhi government initiative.'
            },
            {
                'name': 'Sultanpur Lake',
                'body_type': 'Lake',
                'latitude': 28.4697,
                'longitude': 76.8892,
                'description': 'Sultanpur National Park wetland near Gurugram border. Bird sanctuary with good water quality.'
            }
        ]

        water_bodies = []
        for wb_data in water_bodies_data:
            wb = WaterBody(**wb_data)
            db.session.add(wb)
            water_bodies.append(wb)

        db.session.flush()  # Get IDs

        # 3. Create threshold configurations
        print("   ⚙️  Setting up CPCB threshold standards...")
        thresholds = [
            ThresholdConfig(parameter='ph', display_name='pH Level', unit='', min_safe=6.5, max_safe=8.5, critical_low=5.0, critical_high=9.5),
            ThresholdConfig(parameter='dissolved_oxygen', display_name='Dissolved Oxygen', unit='mg/L', min_safe=5.0, max_safe=14.0, critical_low=3.0, critical_high=None),
            ThresholdConfig(parameter='bod', display_name='Biochemical Oxygen Demand', unit='mg/L', min_safe=0, max_safe=3.0, critical_low=None, critical_high=6.0),
            ThresholdConfig(parameter='temperature', display_name='Temperature', unit='°C', min_safe=10.0, max_safe=35.0, critical_low=5.0, critical_high=40.0),
            ThresholdConfig(parameter='turbidity', display_name='Turbidity', unit='NTU', min_safe=0, max_safe=5.0, critical_low=None, critical_high=10.0),
            ThresholdConfig(parameter='tds', display_name='Total Dissolved Solids', unit='mg/L', min_safe=0, max_safe=500, critical_low=None, critical_high=1000),
            ThresholdConfig(parameter='conductivity', display_name='Conductivity', unit='µS/cm', min_safe=0, max_safe=800, critical_low=None, critical_high=1500),
        ]
        for t in thresholds:
            db.session.add(t)

        # 4. Generate 24 hours of historical sensor data
        print("   📊 Generating 24 hours of historical data...")
        now = datetime.now(timezone.utc)
        total_readings = 0
        total_alerts = 0

        # Generate readings every 30 seconds for last 24 hours = ~2880 per water body
        # For demo, let's do every 2 minutes = 720 per water body
        intervals = 720
        for i in range(intervals):
            timestamp = now - timedelta(minutes=(intervals - i) * 2)
            tick = i

            for wb in water_bodies:
                reading_data = generate_reading(wb.name, tick)
                if not reading_data:
                    continue

                sr = SensorReading(
                    water_body_id=wb.id,
                    timestamp=timestamp,
                    **reading_data
                )
                db.session.add(sr)
                total_readings += 1

                # Check thresholds and create alerts (sample only some)
                if i % 10 == 0:  # Check every 10th reading to avoid too many alerts
                    alerts = check_thresholds(reading_data, wb.name)
                    for alert_data in alerts:
                        alert = Alert(
                            water_body_id=wb.id,
                            parameter=alert_data['parameter'],
                            value=alert_data['value'],
                            threshold_breached=alert_data['threshold_breached'],
                            severity=alert_data['severity'],
                            message=alert_data['message'],
                            created_at=timestamp
                        )
                        db.session.add(alert)
                        total_alerts += 1

            # Commit in batches
            if i % 100 == 0:
                db.session.commit()
                progress = (i / intervals) * 100
                print(f"   ... {progress:.0f}% complete ({total_readings} readings, {total_alerts} alerts)")

        db.session.commit()

        print(f"\n✅ Database seeded successfully!")
        print(f"   📊 Total sensor readings: {total_readings}")
        print(f"   ⚠️  Total alerts generated: {total_alerts}")
        print(f"   🗺️  Water bodies: {len(water_bodies)}")
        print(f"   👤 Users: admin (admin123), demo (demo123)")
        print(f"\n🚀 Run 'python app.py' to start the server!")


if __name__ == '__main__':
    seed_database()
