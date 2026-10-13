from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.admin.router import auth_router as admin_auth_router
from app.admin.router import router as admin_control_router
from app.auth.customer import router as customer_auth_router
from app.auth.seller import router as seller_auth_router
from app.auth.session import router as session_router
from app.auth.tokens import router as account_token_router
from app.catalog.admin import router as admin_router
from app.catalog.cart import router as cart_router
from app.catalog.commerce import router as commerce_router
from app.catalog.designs import router as designs_router
from app.catalog.media import router as media_router
from app.catalog.product_admin import router as product_admin_router
from app.catalog.quotes import router as quotes_router
from app.catalog.router import router as catalog_router
from app.core.config import settings
from app.customer.engagement import router as product_engagement_router
from app.customer.router import router as customer_account_router
from app.customization.designs import router as saved_designs_router
from app.customization.uploads import admin_router as artwork_admin_router
from app.customization.uploads import router as artwork_router
from app.customization.uploads import seller_router as artwork_seller_router
from app.fulfillment.admin_jobs import router as admin_print_jobs_router
from app.fulfillment.confirmation import router as payment_confirmation_router
from app.fulfillment.customer_orders import router as customer_orders_router
from app.fulfillment.seller_jobs import router as seller_print_jobs_router
from app.fulfillment.seller_orders import router as seller_orders_router
from app.marketplace.approvals import router as seller_approvals_router
from app.marketplace.categories import router as seller_categories_router
from app.marketplace.dashboard import router as seller_dashboard_router
from app.marketplace.mockups import router as seller_mockups_router
from app.marketplace.pricing_admin import router as seller_pricing_router
from app.marketplace.print_areas import router as seller_print_areas_router
from app.marketplace.products import moderation_router as seller_product_moderation_router
from app.marketplace.products import router as seller_products_router
from app.marketplace.storefronts import router as storefronts_router
from app.marketplace.templates import admin_router as print_area_admin_router
from app.marketplace.templates import seller_router as print_area_template_router
from app.notifications.events import router as notifications_router
from app.support.router import router as support_router


@asynccontextmanager
async def lifespan(_app):
    if settings.app_env == "production":
        from app.core.readiness import production_issues
        issues=production_issues(settings)
        if issues:
            raise RuntimeError("Production configuration incomplete: " + "; ".join(issues))
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Printezy.shop API",
    version="0.1.0",
    docs_url="/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)


@app.middleware("http")
async def limited_launch_guard(request: Request, call_next):
    path = request.url.path.rstrip("/")
    disabled = {
        "/api/v1/auth/customer/register", "/api/v1/auth/seller/register",
        "/api/v1/auth/verification/resend", "/api/v1/auth/password/forgot",
        "/api/v1/orders",
    }
    if settings.limited_launch and request.method not in {"GET", "HEAD", "OPTIONS"} and (
        path in disabled or path.startswith("/api/v1/payments/")
    ):
        return JSONResponse(status_code=503, content={"error": {
            "code": "LIMITED_LAUNCH",
            "message": "Online checkout, new registrations and email recovery are temporarily unavailable during our limited launch.",
        }})
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-CSRF-Token", "X-CSRF-Bootstrap", "X-Admin-Key", "X-Cart-Token"],
)
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(admin_auth_router, prefix="/api/v1")
app.include_router(admin_control_router, prefix="/api/v1")
app.include_router(quotes_router, prefix="/api/v1")
app.include_router(commerce_router, prefix="/api/v1")
app.include_router(designs_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(product_admin_router, prefix="/api/v1")
app.include_router(cart_router, prefix="/api/v1")
app.include_router(media_router, prefix="/api/v1")
app.include_router(customer_auth_router, prefix="/api/v1")
app.include_router(session_router, prefix="/api/v1")
app.include_router(seller_auth_router, prefix="/api/v1")
app.include_router(account_token_router, prefix="/api/v1")
app.include_router(customer_account_router, prefix="/api/v1")
app.include_router(product_engagement_router, prefix="/api/v1")
app.include_router(seller_categories_router, prefix="/api/v1")
app.include_router(seller_dashboard_router, prefix="/api/v1")
app.include_router(seller_products_router, prefix="/api/v1")
app.include_router(seller_product_moderation_router, prefix="/api/v1")
app.include_router(seller_mockups_router, prefix="/api/v1")
app.include_router(seller_print_areas_router, prefix="/api/v1")
app.include_router(print_area_template_router, prefix="/api/v1")
app.include_router(print_area_admin_router, prefix="/api/v1")
app.include_router(seller_pricing_router, prefix="/api/v1")
app.include_router(saved_designs_router, prefix="/api/v1")
app.include_router(artwork_router, prefix="/api/v1")
app.include_router(artwork_seller_router, prefix="/api/v1")
app.include_router(artwork_admin_router, prefix="/api/v1")
app.include_router(payment_confirmation_router, prefix="/api/v1")
app.include_router(customer_orders_router, prefix="/api/v1")
app.include_router(admin_print_jobs_router, prefix="/api/v1")
app.include_router(seller_print_jobs_router, prefix="/api/v1")
app.include_router(seller_orders_router, prefix="/api/v1")
app.include_router(seller_approvals_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
app.include_router(support_router, prefix="/api/v1")
app.include_router(storefronts_router, prefix="/api/v1")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    origin=request.headers.get("origin")
    if request.method not in {"GET","HEAD","OPTIONS"} and origin and origin.rstrip("/")!=settings.frontend_origin.rstrip("/"):
        return JSONResponse(status_code=403,content={"error":{"code":"ORIGIN_REJECTED","message":"Request origin is not permitted."}})
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    if request.url.path.startswith(("/api/v1/support","/api/v1/admin","/api/v1/auth","/api/v1/customer","/api/v1/notifications")):
        response.headers["Cache-Control"]="private, no-store"
    if settings.app_env=="production":
        response.headers["Strict-Transport-Security"]="max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and "code" in exc.detail and "message" in exc.detail:
        error = exc.detail
    else:
        error = {"code": "REQUEST_FAILED", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": error}, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"error": {"code": "VALIDATION_ERROR", "message": "Please check the submitted values."}})


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
