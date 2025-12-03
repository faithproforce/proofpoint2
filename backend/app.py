"""
Updated app.py for B2B In-House Deployment Model
Removes subscription endpoints, keeps only admin and auth

"""
from flask import Flask
from flask_cors import CORS
from config import Config
import os

def create_app(config_class=Config):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Enable CORS
    CORS(
        app,
        resources={r"/*": {
            "origins": "http://localhost:5173",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }}
    )

    # Create necessary directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

    # Register blueprints
    from api.v1.auth import auth_bp
    from api.v1.statements import statements_bp
    from api.v1.analysis import analysis_bp
    from api.v1.chat import chat_bp
    from api.v1.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(statements_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(admin_bp)

    # Health check endpoint
    @app.route('/health')
    def health():
        return {'status': 'healthy', 'version': 'v2.0-b2b'}, 200

    @app.route('/')
    def index():
        return {
            'message': 'Bank Statement Analyzer API - B2B Deployment',
            'version': 'v2.0-b2b',
            'model': 'In-House License Management',
            'endpoints': {
                'auth': '/api/v1/auth',
                'statements': '/api/v1/statements',
                'analysis': '/api/v1/analysis',
                'chat': '/api/v1/chat',
                'admin': '/api/v1/admin (internal use only)'
            }
        }, 200

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5003)
