from fastapi import APIRouter

from app.api.v1.endpoints import activities, ai_coach, analytics, auth, emissions, gamification, goals, ml, users

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(activities.router, prefix="/activities", tags=["activities"])
api_router.include_router(emissions.router, prefix="/emissions", tags=["emissions"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(goals.router, prefix="/goals", tags=["goals"])
api_router.include_router(ai_coach.router, prefix="/ai-coach", tags=["ai-coach"])
api_router.include_router(gamification.router, prefix="/gamification", tags=["gamification"])
api_router.include_router(ml.router, prefix="/ml", tags=["ml"])

