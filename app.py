from flask import Flask
from flask_cors import CORS
from config import Config
import os

def create_app(config_class=Config):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Enable CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Create necessary directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

    # Register blueprints
    from api.v1.auth import auth_bp
    from api.v1.statements import statements_bp
    from api.v1.analysis import analysis_bp
    from api.v1.chat import chat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(statements_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(chat_bp)

    # Health check endpoint
    @app.route('/health')
    def health():
        return {'status': 'healthy', 'version': 'v1'}, 200

    @app.route('/')
    def index():
        return {
            'message': 'Bank Statement Analyzer API',
            'version': 'v1',
            'endpoints': {
                'auth': '/api/v1/auth',
                'statements': '/api/v1/statements',
                'analysis': '/api/v1/analysis',
                'chat': '/api/v1/chat'
            }
        }, 200

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5003)
