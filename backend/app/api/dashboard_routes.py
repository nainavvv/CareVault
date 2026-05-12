from flask import Blueprint

from app.middleware.auth_guard import login_required
from app.services.dashboard_service import DashboardService
from app.utils.response import success_response


dashboard_blueprint = Blueprint("dashboard", __name__)
dashboard_service = DashboardService()


@dashboard_blueprint.get("/summary")
@login_required
def get_dashboard_summary(current_user):
    summary = dashboard_service.get_summary(current_user["id"])
    return success_response("Dashboard summary loaded successfully.", summary)


@dashboard_blueprint.get("/family-insights")
@login_required
def get_family_insights(current_user):
    insights = dashboard_service.get_family_insights(current_user["id"])
    return success_response("Family health insights loaded successfully.", insights)
