"""
JalDrishti — Alert Routes
Fetch, filter, mark-read, and get statistics for alerts.
"""

from flask import Blueprint, request, jsonify
from flask_login import login_required
from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from models import db, Alert, WaterBody

alerts_bp = Blueprint('alerts', __name__, url_prefix='/api/alerts')


@alerts_bp.route('', methods=['GET'])
@login_required
def get_alerts():
    """Get all alerts with optional filtering."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    severity = request.args.get('severity')  # 'warning' or 'critical'
    water_body_id = request.args.get('water_body_id', type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'

    query = Alert.query

    if severity:
        query = query.filter_by(severity=severity)
    if water_body_id:
        query = query.filter_by(water_body_id=water_body_id)
    if unread_only:
        query = query.filter_by(is_read=False)

    query = query.order_by(Alert.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'alerts': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200


@alerts_bp.route('/unread', methods=['GET'])
@login_required
def get_unread_count():
    """Get count of unread alerts."""
    count = Alert.query.filter_by(is_read=False).count()
    critical = Alert.query.filter_by(is_read=False, severity='critical').count()
    warning = Alert.query.filter_by(is_read=False, severity='warning').count()

    return jsonify({
        'total_unread': count,
        'critical': critical,
        'warning': warning
    }), 200


@alerts_bp.route('/<int:alert_id>/read', methods=['PUT'])
@login_required
def mark_read(alert_id):
    """Mark an alert as read."""
    alert = Alert.query.get_or_404(alert_id)
    alert.is_read = True
    db.session.commit()
    return jsonify({'message': 'Alert marked as read', 'alert': alert.to_dict()}), 200


@alerts_bp.route('/read-all', methods=['PUT'])
@login_required
def mark_all_read():
    """Mark all alerts as read."""
    Alert.query.filter_by(is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'message': 'All alerts marked as read'}), 200


@alerts_bp.route('/stats', methods=['GET'])
@login_required
def get_stats():
    """Get alert statistics for the last 24 hours."""
    since = datetime.now(timezone.utc) - timedelta(hours=24)

    # Count by severity
    severity_counts = db.session.query(
        Alert.severity, func.count(Alert.id)
    ).filter(Alert.created_at >= since).group_by(Alert.severity).all()

    # Count by water body
    wb_counts = db.session.query(
        WaterBody.name, func.count(Alert.id)
    ).join(WaterBody).filter(
        Alert.created_at >= since
    ).group_by(WaterBody.name).all()

    # Count by parameter
    param_counts = db.session.query(
        Alert.parameter, func.count(Alert.id)
    ).filter(Alert.created_at >= since).group_by(Alert.parameter).all()

    return jsonify({
        'period': '24h',
        'by_severity': {s: c for s, c in severity_counts},
        'by_water_body': {name: c for name, c in wb_counts},
        'by_parameter': {p: c for p, c in param_counts},
        'total': sum(c for _, c in severity_counts)
    }), 200


@alerts_bp.route('/recent', methods=['GET'])
@login_required
def get_recent():
    """Get the most recent alerts (last 20)."""
    alerts = Alert.query.order_by(Alert.created_at.desc()).limit(20).all()
    return jsonify({'alerts': [a.to_dict() for a in alerts]}), 200
