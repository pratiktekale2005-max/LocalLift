from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.ai import router as ai_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.billing import router as billing_router
from app.api.v1.businesses import router as businesses_router
from app.api.v1.categories import router as categories_router
from app.api.v1.customers import router as customers_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.enquiries import router as enquiries_router
from app.api.v1.health import router as health_router
from app.api.v1.insights import router as insights_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.invoices import router as invoices_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.orders import router as orders_router
from app.api.v1.products import router as products_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.storefront import router as storefront_router
from app.api.v1.support import router as support_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(categories_router)
api_router.include_router(businesses_router)
api_router.include_router(products_router)
api_router.include_router(customers_router)
api_router.include_router(enquiries_router)
api_router.include_router(orders_router)
api_router.include_router(inventory_router)
api_router.include_router(invoices_router)
api_router.include_router(analytics_router)
api_router.include_router(insights_router)
api_router.include_router(notifications_router)
api_router.include_router(ai_router)
api_router.include_router(billing_router)
api_router.include_router(reviews_router)
api_router.include_router(support_router)
api_router.include_router(storefront_router)
api_router.include_router(dashboard_router)
api_router.include_router(admin_router)
