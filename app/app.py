# app.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import settings
from app.api.chatbot.service import ChatbotService


def get_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0",
        docs_url=f"{settings.API_PREFIX}/docs/",
        redoc_url=f"{settings.API_PREFIX}/redoc/",
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # preload models
    ChatbotService.init_models()

    #  index route for health check
    @app.get(f"{settings.API_PREFIX}/health-check", name="Health Check")
    async def root():
        return {"message": "I am alive!"}

    app.include_router(router=api_router, prefix=settings.API_PREFIX)

    return app
