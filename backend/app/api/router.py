from fastapi import APIRouter

from app.api.routes import (
    admin,
    auth,
    chat,
    craftsmen,
    delivery,
    insights,
    jobs,
    listings,
    me,
    meta,
    notifications,
    orders,
    plans,
    products,
    profiles,
    projects,
    reference,
    reports,
    requests,
    reviews,
    saved,
)

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(profiles.sellers)
api_router.include_router(profiles.craftsmen)
api_router.include_router(craftsmen.me)  # before /craftsmen/{craftsman_id}
api_router.include_router(insights.craftsmen)
api_router.include_router(insights.sellers)
api_router.include_router(products.mine)
api_router.include_router(craftsmen.public)
api_router.include_router(reference.router)
api_router.include_router(listings.router)
api_router.include_router(listings.mine)
api_router.include_router(products.router)
api_router.include_router(projects.router)
api_router.include_router(plans.router)
api_router.include_router(orders.router)
api_router.include_router(requests.router)
api_router.include_router(jobs.quotes_router)
api_router.include_router(jobs.router)
api_router.include_router(delivery.router)
api_router.include_router(notifications.router)
api_router.include_router(reviews.router)
api_router.include_router(reviews.public)
api_router.include_router(chat.router)
api_router.include_router(saved.router)
api_router.include_router(reports.router)
api_router.include_router(admin.router)
