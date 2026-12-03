from fastapi import APIRouter

from app.api.v1.endpoints import auth, agents, conversations, evaluations, policies, incidents, adversarial, regression, deployment, dashboard, reports

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(agents.router)
api_router.include_router(conversations.router)
api_router.include_router(evaluations.router)
api_router.include_router(policies.router)
api_router.include_router(incidents.router)
api_router.include_router(adversarial.router)
api_router.include_router(regression.router)
api_router.include_router(deployment.router)
api_router.include_router(dashboard.router)
api_router.include_router(reports.router)
