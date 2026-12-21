from fastapi import APIRouter

from app.api.v1.routes import (
    audit_logs,
    auth,
    casepapers,
    form_instances,
    form_schemas,
    media,
    medicines,
    patients,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(patients.router)
api_router.include_router(casepapers.router)
api_router.include_router(form_schemas.router)
api_router.include_router(form_instances.router)
api_router.include_router(media.router)
api_router.include_router(medicines.router)
api_router.include_router(audit_logs.router)
