"""
JalDrishti — Sensor Data Routes
Latest readings, historical data, SSE stream, summary stats.
"""

import json
import time
from flask import Blueprint, request, jsonify, Response, current_app
from flask_login import login_required
from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from models import db, SensorReading, WaterBody

sensors_bp = Blueprint('sensors', __name__, url_prefix='/api/sensors')


@sensors_bp.route('/latest', methods=['GET'])
@login_required
def get_latest():
    """Get the latest reading for each water body."""
    water_bodies = WaterBody.query.all()
    results = []

    for wb in water_bodies:
        latest = SensorReading.query.filter_by(water_body_id=wb.id) \
            .order_by(SensorReading.timestamp.desc()).first()

        wb_data = wb.to_dict()
        wb_data['latest_reading'] = latest.to_dict() if latest else None
        results.append(wb_data)

    return jsonify({'water_bodies': results}), 200


@sensors_bp.route('/<int:water_body_id>/history', methods=['GET'])
@login_required
def get_history(water_body_id):
    """Get historical readings for a water body."""
    wb = WaterBody.query.get_or_404(water_body_id)

    # Parse query params
    hours = request.args.get('hours', 24, type=int)
    limit = request.args.get('limit', 200, type=int)

    since = datetime.now(timezone.utc) - timedelta(hours=hours)

    readings = SensorReading.query.filter(
        SensorReading.water_body_id == water_body_id,
        SensorReading.timestamp >= since
    ).order_by(SensorReading.timestamp.asc()).limit(limit).all()

    return jsonify({
        'water_body': wb.to_dict(),
        'readings': [r.to_dict() for r in readings],
        'count': len(readings)
    }), 200


@sensors_bp.route('/stream', methods=['GET'])
def stream():
    """Server-Sent Events endpoint for real-time data."""
    # Capture simulator reference before entering the generator
    simulator = current_app.config.get('SIMULATOR')

    def event_stream():
        while True:
            try:
                if simulator and simulator.latest_readings:
                    data = {
                        'readings': list(simulator.latest_readings.values()),
                        'alerts': simulator.latest_alerts,
                        'timestamp': datetime.now(timezone.utc).isoformat()
                    }
                    yield f"data: {json.dumps(data)}\n\n"
                else:
                    yield f"data: {json.dumps({'readings': [], 'alerts': [], 'timestamp': datetime.now(timezone.utc).isoformat()})}\n\n"
            except GeneratorExit:
                return
            except Exception:
                yield f"data: {json.dumps({'readings': [], 'alerts': []})}\n\n"
            time.sleep(5)

    return Response(
        event_stream(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )


@sensors_bp.route('/summary', methods=['GET'])
@login_required
def get_summary():
    """Get aggregate statistics for all water bodies."""
    hours = request.args.get('hours', 24, type=int)
    since = datetime.now(timezone.utc) - timedelta(hours=hours)

    water_bodies = WaterBody.query.all()
    results = []

    for wb in water_bodies:
        stats = db.session.query(
            func.avg(SensorReading.ph).label('avg_ph'),
            func.min(SensorReading.ph).label('min_ph'),
            func.max(SensorReading.ph).label('max_ph'),
            func.avg(SensorReading.dissolved_oxygen).label('avg_do'),
            func.avg(SensorReading.bod).label('avg_bod'),
            func.avg(SensorReading.temperature).label('avg_temp'),
            func.avg(SensorReading.turbidity).label('avg_turb'),
            func.avg(SensorReading.tds).label('avg_tds'),
            func.avg(SensorReading.conductivity).label('avg_cond'),
            func.count(SensorReading.id).label('reading_count')
        ).filter(
            SensorReading.water_body_id == wb.id,
            SensorReading.timestamp >= since
        ).first()

        results.append({
            'water_body': wb.to_dict(),
            'stats': {
                'avg_ph': round(stats.avg_ph, 2) if stats.avg_ph else None,
                'min_ph': round(stats.min_ph, 2) if stats.min_ph else None,
                'max_ph': round(stats.max_ph, 2) if stats.max_ph else None,
                'avg_dissolved_oxygen': round(stats.avg_do, 2) if stats.avg_do else None,
                'avg_bod': round(stats.avg_bod, 2) if stats.avg_bod else None,
                'avg_temperature': round(stats.avg_temp, 2) if stats.avg_temp else None,
                'avg_turbidity': round(stats.avg_turb, 2) if stats.avg_turb else None,
                'avg_tds': round(stats.avg_tds, 2) if stats.avg_tds else None,
                'avg_conductivity': round(stats.avg_cond, 2) if stats.avg_cond else None,
                'reading_count': stats.reading_count
            }
        })

    return jsonify({'summaries': results}), 200


@sensors_bp.route('/water-bodies', methods=['GET'])
@login_required
def get_water_bodies():
    """Get all water bodies."""
    water_bodies = WaterBody.query.all()
    return jsonify({'water_bodies': [wb.to_dict() for wb in water_bodies]}), 200
