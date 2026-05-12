import os

from flask import Flask
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge

from app.api.auth_routes import auth_blueprint
from app.api.dashboard_routes import dashboard_blueprint
from app.api.document_routes import document_blueprint
from app.api.health_routes import health_blueprint
from app.api.member_routes import member_blueprint
from app.config.settings import get_config
from app.utils.response import error_response


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(get_config())

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is required to start CareVault.")

    os.makedirs(app.config["UPLOAD_ROOT"], exist_ok=True)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
    )

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_file(_error):
        return error_response("File size must not exceed 10MB.", 413)

    app.register_blueprint(health_blueprint, url_prefix="/api/health")
    app.register_blueprint(auth_blueprint, url_prefix="/api/auth")
    app.register_blueprint(dashboard_blueprint, url_prefix="/api/dashboard")
    app.register_blueprint(member_blueprint, url_prefix="/api/members")
    app.register_blueprint(document_blueprint, url_prefix="/api/documents")

    return app
