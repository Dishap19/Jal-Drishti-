"""
JalDrishti — Main Flask Application
Online Real-Time Survey & Monitoring of Water Bodies in Delhi
"""

import os
from flask import Flask, send_from_directory, redirect, url_for
from flask_cors import CORS
from flask_login import LoginManager
from models import db, User
from simulator import SensorSimulator

# Configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), 'frontend')


def create_app():
    app = Flask(__name__, static_folder=None)

    # App configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'jaldrishti-secret-key-2025-delhi-water')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(BASE_DIR, "jaldrishti.db")}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

    # Initialize extensions
    db.init_app(app)
    CORS(app, supports_credentials=True)

    # Login manager
    login_manager = LoginManager()
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        # For API requests
        from flask import request, jsonify
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Authentication required'}), 401
        return redirect('/')

    # Register blueprints
    from routes.auth import auth_bp
    from routes.sensors import sensors_bp
    from routes.alerts import alerts_bp
    from routes.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(sensors_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(reports_bp)

    # Serve frontend static files
    @app.route('/')
    @app.route('/login')
    def serve_index():
        return send_from_directory(FRONTEND_DIR, 'index.html')

    @app.route('/dashboard')
    def serve_dashboard():
        return send_from_directory(FRONTEND_DIR, 'dashboard.html')

    @app.route('/reports')
    def serve_reports():
        return send_from_directory(FRONTEND_DIR, 'reports.html')

    @app.route('/css/<path:filename>')
    def serve_css(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'css'), filename)

    @app.route('/js/<path:filename>')
    def serve_js(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'js'), filename)

    @app.route('/assets/<path:filename>')
    def serve_assets(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, 'assets'), filename)

    # Enable WAL mode for SQLite
    with app.app_context():
        db.create_all()
        try:
            db.session.execute(db.text("PRAGMA journal_mode=WAL"))
            db.session.commit()
        except Exception:
            pass

    return app


def main():
    app = create_app()

    # Start sensor simulator
    simulator = SensorSimulator(app, interval=5)
    app.config['SIMULATOR'] = simulator
    simulator.start()

    print("\n" + "=" * 60)
    print("🌊  JalDrishti — Delhi Water Bodies Monitoring System")
    print("=" * 60)
    print(f"🌐  Dashboard:  http://localhost:5000")
    print(f"📊  Reports:    http://localhost:5000/reports")
    print(f"🔌  API Base:   http://localhost:5000/api/")
    print("=" * 60)
    print("📋  Default Login: admin / admin123")
    print("=" * 60 + "\n")

    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    finally:
        simulator.stop()


if __name__ == '__main__':
    main()
