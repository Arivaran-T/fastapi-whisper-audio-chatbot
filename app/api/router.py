from fastapi.routing import APIRouter

from app.api.chatbot.route import router as chatbot_router

api_router = APIRouter()

api_router.include_router(router=chatbot_router, prefix="/chatbot", tags=["chatbot"])
