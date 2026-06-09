from fastapi import APIRouter

from app.api import chat, copy, product, system

api_router = APIRouter()
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(product.router, prefix="/product", tags=["product"])
api_router.include_router(copy.router, prefix="/copy", tags=["copy"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
