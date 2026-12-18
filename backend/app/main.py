import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_error_handlers
from app.api.routes import auth, courier_types, couriers, depot, health, me, parcels, plans
from app.background import lifespan
from app.config import get_settings

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = get_settings()
    app = FastAPI(title="Маршрут — сервер планування доставки", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(couriers.router, prefix=API_PREFIX)
    app.include_router(courier_types.router, prefix=API_PREFIX)
    app.include_router(parcels.router, prefix=API_PREFIX)
    app.include_router(depot.router, prefix=API_PREFIX)
    app.include_router(plans.router, prefix=API_PREFIX)
    app.include_router(me.router, prefix=API_PREFIX)
    app.include_router(me.status_router, prefix=API_PREFIX)
    return app


app = create_app()
