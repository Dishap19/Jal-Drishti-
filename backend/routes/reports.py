"""
JalDrishti — Reports Routes
Daily/weekly summaries, historical data export, water body reports.
"""

import csv
import io
from flask import Blueprint, request, jsonify, Response
from flask_login import login_required
from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from models import db, SensorReading, WaterBody, Alert

reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')


@reports_bp.route('/daily', methods=['GET'])
@login_required
def daily_report():
    """Get daily summary for all water bodies."""
    date_str = request.args.get('date')
    if date_str:
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    else:
        target_date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    next_date = target_date + timedelta(days=1)
    water_bodies = WaterBody.query.all()
    report = []

    for wb in water_bodies:
        stats = db.session.query(
            func.avg(SensorReading.ph).label('avg_ph'),
            func.avg(SensorReading.dissolved_oxygen).label('avg_do'),
            func.avg(SensorReading.bod).label('avg_bod'),
            func.avg(SensorReading.temperature).label('avg_temp'),
            func.avg(SensorReading.turbidity).label('avg_turb'),
            func.avg(SensorReading.tds).label('avg_tds'),
            func.avg(SensorReading.conductivity).label('avg_cond'),
            func.min(SensorReading.ph).label('min_ph'),
            func.max(SensorReading.ph).label('max_ph'),
            func.min(SensorReading.dissolved_oxygen).label('min_do'),
            func.max(SensorReading.dissolved_oxygen).label('max_do'),
            func.count(SensorReading.id).label('readings')
        ).filter(
            SensorReading.water_body_id == wb.id,
            SensorReading.timestamp >= target_date,
            SensorReading.timestamp < next_date
        ).first()

        alert_count = Alert.query.filter(
            Alert.water_body_id == wb.id,
            Alert.created_at >= target_date,
            Alert.created_at < next_date
        ).count()

        def safe_round(v):
            return round(v, 2) if v is not None else None

        report.append({
            'water_body': wb.to_dict(),
            'date': target_date.strftime('%Y-%m-%d'),
            'readings_count': stats.readings,
            'alert_count': alert_count,
            'averages': {
                'ph': safe_round(stats.avg_ph),
                'dissolved_oxygen': safe_round(stats.avg_do),
                'bod': safe_round(stats.avg_bod),
                'temperature': safe_round(stats.avg_temp),
                'turbidity': safe_round(stats.avg_turb),
                'tds': safe_round(stats.avg_tds),
                'conductivity': safe_round(stats.avg_cond)
            },
            'ranges': {
                'ph': {'min': safe_round(stats.min_ph), 'max': safe_round(stats.max_ph)},
                'dissolved_oxygen': {'min': safe_round(stats.min_do), 'max': safe_round(stats.max_do)}
            }
        })

    return jsonify({'report': report, 'date': target_date.strftime('%Y-%m-%d')}), 200


@reports_bp.route('/weekly', methods=['GET'])
@login_required
def weekly_report():
    """Get weekly trend data for a water body."""
    water_body_id = request.args.get('water_body_id', type=int)
    if not water_body_id:
        return jsonify({'error': 'water_body_id is required'}), 400

    wb = WaterBody.query.get_or_404(water_body_id)
    now = datetime.now(timezone.utc)
    trends = []

    for i in range(7):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        stats = db.session.query(
            func.avg(SensorReading.ph).label('avg_ph'),
            func.avg(SensorReading.dissolved_oxygen).label('avg_do'),
            func.avg(SensorReading.bod).label('avg_bod'),
            func.avg(SensorReading.temperature).label('avg_temp'),
            func.avg(SensorReading.turbidity).label('avg_turb'),
            func.avg(SensorReading.tds).label('avg_tds'),
            func.count(SensorReading.id).label('readings')
        ).filter(
            SensorReading.water_body_id == water_body_id,
            SensorReading.timestamp >= day_start,
            SensorReading.timestamp < day_end
        ).first()

        def safe_round(v):
            return round(v, 2) if v is not None else None

        trends.append({
            'date': day_start.strftime('%Y-%m-%d'),
            'avg_ph': safe_round(stats.avg_ph),
            'avg_dissolved_oxygen': safe_round(stats.avg_do),
            'avg_bod': safe_round(stats.avg_bod),
            'avg_temperature': safe_round(stats.avg_temp),
            'avg_turbidity': safe_round(stats.avg_turb),
            'avg_tds': safe_round(stats.avg_tds),
            'readings_count': stats.readings
        })

    trends.reverse()
    return jsonify({'water_body': wb.to_dict(), 'trends': trends}), 200


@reports_bp.route('/export', methods=['GET'])
@login_required
def export_csv():
    """Export historical sensor data as CSV."""
    water_body_id = request.args.get('water_body_id', type=int)
    hours = request.args.get('hours', 24, type=int)
    since = datetime.now(timezone.utc) - timedelta(hours=hours)

    query = SensorReading.query.filter(SensorReading.timestamp >= since)
    if water_body_id:
        query = query.filter_by(water_body_id=water_body_id)

    readings = query.order_by(SensorReading.timestamp.desc()).limit(5000).all()

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'ID', 'Water Body', 'Timestamp', 'pH', 'Dissolved Oxygen (mg/L)',
        'BOD (mg/L)', 'Temperature (°C)', 'Turbidity (NTU)',
        'TDS (mg/L)', 'Conductivity (µS/cm)'
    ])

    for r in readings:
        writer.writerow([
            r.id, r.water_body.name if r.water_body else 'N/A',
            r.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            r.ph, r.dissolved_oxygen, r.bod, r.temperature,
            r.turbidity, r.tds, r.conductivity
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=jaldrishti_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
    )


@reports_bp.route('/water-bodies', methods=['GET'])
@login_required
def water_body_status():
    """Get all water bodies with their current status."""
    water_bodies = WaterBody.query.all()
    results = []

    for wb in water_bodies:
        latest = SensorReading.query.filter_by(water_body_id=wb.id) \
            .order_by(SensorReading.timestamp.desc()).first()

        recent_alerts = Alert.query.filter(
            Alert.water_body_id == wb.id,
            Alert.created_at >= datetime.now(timezone.utc) - timedelta(hours=1)
        ).count()

        # Calculate simple health score
        health = 'good'
        if latest:
            issues = 0
            if latest.ph and (latest.ph < 6.5 or latest.ph > 8.5):
                issues += 1
            if latest.dissolved_oxygen and latest.dissolved_oxygen < 5.0:
                issues += 1
            if latest.bod and latest.bod > 3.0:
                issues += 1
            if latest.turbidity and latest.turbidity > 5.0:
                issues += 1
            if latest.tds and latest.tds > 500:
                issues += 1

            if issues >= 3:
                health = 'critical'
            elif issues >= 1:
                health = 'warning'

        wb_data = wb.to_dict()
        wb_data['latest_reading'] = latest.to_dict() if latest else None
        wb_data['recent_alerts'] = recent_alerts
        wb_data['health'] = health
        results.append(wb_data)

    return jsonify({'water_bodies': results}), 200
