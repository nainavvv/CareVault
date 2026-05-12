from flask import Blueprint

from app.utils.response import success_response


health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/")
def health_check():
    return success_response(
        message="CareVault backend is running.",
        data={"status": "ok"},
    )
