"""Error code registry (P1.4).

Every error code the API can return is listed in ERROR_CODES. Clients read this one
file (or GET /api/v1/meta/error-codes) for the full list. Every error response has the shape:

    {"error": {"code": "NOT_FOUND", "message": "...", "details": {...} | null}}

Add new codes here when a phase introduces them; never raise a code that is not listed.
"""

from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


@dataclass(frozen=True)
class ErrorCode:
    code: str
    status: int
    message: str


_CODES = [
    # Generic
    ErrorCode("VALIDATION_ERROR", 422, "The request data is invalid."),
    ErrorCode("BAD_REQUEST", 400, "The request could not be processed."),
    ErrorCode("NOT_FOUND", 404, "The requested resource was not found."),
    ErrorCode("METHOD_NOT_ALLOWED", 405, "This method is not allowed on this path."),
    ErrorCode("CONFLICT", 409, "The request conflicts with the current state."),
    ErrorCode("INTERNAL_ERROR", 500, "Something went wrong on the server."),
    # Hardening (phase 24)
    ErrorCode("RATE_LIMITED", 429, "Too many attempts. Wait a little and try again."),
    ErrorCode("REQUEST_TOO_LARGE", 413, "The request body is too large."),
    # Auth and access (used from the auth and capabilities phases)
    ErrorCode("UNAUTHORIZED", 401, "Authentication is required."),
    ErrorCode("INVALID_CREDENTIALS", 401, "Email or password is incorrect."),
    ErrorCode("TOKEN_EXPIRED", 401, "The access token has expired."),
    ErrorCode("TOKEN_INVALID", 401, "The access token is invalid."),
    ErrorCode("REFRESH_TOKEN_INVALID", 401, "The refresh token is invalid, expired or already used."),
    ErrorCode("ACCOUNT_SUSPENDED", 403, "This account is suspended."),
    ErrorCode("EMAIL_TAKEN", 409, "An account with this email already exists."),
    ErrorCode("FORBIDDEN", 403, "You do not have permission for this action."),
    # Capabilities and shared guards (phase 3, C21 to C24)
    ErrorCode("CAPABILITY_REQUIRED", 403, "This action needs an approved seller or craftsman profile."),
    ErrorCode("CAPABILITY_PENDING", 403, "Your profile is waiting for admin approval."),
    ErrorCode("PROFILE_SUSPENDED", 403, "This profile is suspended. You can still finish or cancel open work."),
    ErrorCode("ADMIN_NOT_ALLOWED", 403, "Admin accounts cannot buy, sell, quote or review."),
    ErrorCode("NOT_OWNER", 403, "This record belongs to someone else."),
    ErrorCode("NOT_A_PARTY", 403, "You are not a party to this record."),
    ErrorCode("SELF_DEALING", 403, "You cannot buy, request or review your own items or services."),
    # Admin (phase 4)
    ErrorCode("ADMIN_REQUIRED", 403, "This action needs an admin account."),
    ErrorCode("CANNOT_TARGET_SELF", 409, "Admins cannot run this action on their own account."),
    # Profiles
    ErrorCode("PROFILE_EXISTS", 409, "You already have this profile."),
    ErrorCode("PROFILE_NOT_FOUND", 404, "You have not created this profile yet."),
    ErrorCode("PROFILE_INCOMPLETE", 422, "The profile is missing details needed for approval."),
    ErrorCode("UNKNOWN_CATEGORY", 422, "One or more category ids do not exist."),
    # Listings and images (phase 5)
    ErrorCode("UNKNOWN_MATERIAL_TYPE", 422, "This material type does not exist."),
    ErrorCode("UNIT_PARSE_ERROR", 422, "This size could not be read. Use e.g. 18mm, 3/4 in or 8x4 ft."),
    ErrorCode("LISTING_INCOMPLETE", 422, "The listing is missing details needed for review."),
    ErrorCode("LISTING_NOT_EDITABLE", 409, "This listing cannot be edited in its current status."),
    ErrorCode("IMAGE_INVALID", 422, "The file is not a supported image (JPEG, PNG or WebP)."),
    ErrorCode("IMAGE_TOO_LARGE", 413, "The image file is too large."),
    ErrorCode("IMAGE_LIMIT_REACHED", 409, "This item already has the most images allowed."),
    ErrorCode("PRIMARY_IMAGE_EXISTS", 409, "This item already has a primary image."),
    ErrorCode("SELLER_NOT_APPROVED", 409, "The seller profile is not approved, so this listing cannot go live."),
    # Search (phase 6)
    ErrorCode("LOCATION_REQUIRED", 422, "A location is needed: pass lat and lng, or save a pin in your preferences."),
    # Templates and price baseline (phase 7)
    ErrorCode("BASELINE_KEY_EXISTS", 409, "A price baseline item with this key already exists."),
    # Plan engine (phase 8)
    ErrorCode("INVALID_PARAMETERS", 422, "One or more project sizes are outside the allowed range or step."),
    # Plan APIs (phase 10)
    ErrorCode("NO_WORKSHOP_PIN", 422, "This craftsman has no workshop pin, so delivery cannot be costed to it."),
    # Craftsman layer (phase 12)
    ErrorCode("PORTFOLIO_LIMIT_REACHED", 409, "You already have the most portfolio items allowed."),
    ErrorCode("PORTFOLIO_INCOMPLETE", 422, "A portfolio item needs at least one photo before it can be approved."),
    ErrorCode("UNKNOWN_TEMPLATE", 422, "One or more project slugs do not match a published project."),
    # Finished products (phase 13)
    ErrorCode("PRODUCT_CATEGORY_NOT_ALLOWED", 422, "Finished products cannot be listed in this category."),
    ErrorCode("PRODUCT_INCOMPLETE", 422, "The product is missing details needed for review."),
    ErrorCode("PRODUCT_NOT_EDITABLE", 409, "This product cannot be edited in its current status."),
    ErrorCode("CRAFTSMAN_NOT_APPROVED", 409, "The craftsman profile is not approved, so this product cannot go live."),
    # Order placement (phase 14)
    ErrorCode("STALE_PLAN", 409, "Stock or prices changed since this plan was made. Review the updated plan."),
    ErrorCode("ITEM_UNAVAILABLE", 409, "This item is no longer available in the quantity asked for."),
    ErrorCode("PRICE_CHANGED", 409, "The price changed since you last looked. Review the new price."),
    ErrorCode("ORDER_LIMIT_REACHED", 409, "You have reached the limit of open orders."),
    ErrorCode("OPEN_ORDER_EXISTS", 409, "You already have an open order for this item."),
    ErrorCode("NOTHING_TO_ORDER", 422, "This plan uses no marketplace listings, so there is nothing to order."),
    ErrorCode("DELIVERY_NOT_AVAILABLE", 422, "This delivery method is not available for this order."),
    # Order lifecycle (phase 15)
    ErrorCode("ORDER_EXPIRED", 409, "This order passed its deadline and has expired. Its stock was released."),
    ErrorCode("FEE_NOT_REVISABLE", 409, "The delivery fee of this order cannot be revised."),
    ErrorCode("REASON_REQUIRED", 422, "Give a reason for this action."),
    # Phase 16: platform-arranged transport and disputes
    ErrorCode("TRANSPORT_FEE_PENDING", 409, "The admin has not set the transport fee for this order yet."),
    ErrorCode("TRANSPORT_NOT_ARRANGED", 409, "Transport for this order has not been arranged yet."),
    ErrorCode("TRANSPORT_NOT_EDITABLE", 409, "This transport record cannot be changed in its current state."),
    ErrorCode("DISPUTE_WINDOW_CLOSED", 409, "The time to dispute this order has passed."),
    ErrorCode("DISPUTE_EXISTS", 409, "This order or job has already been disputed."),
    ErrorCode("DISPUTE_NOT_OPEN", 409, "This dispute has already been resolved."),
    # Phase 17: requests and quotes
    ErrorCode("REQUEST_LIMIT_REACHED", 409, "You have reached the limit of open job requests."),
    ErrorCode("CRAFTSMAN_UNAVAILABLE", 409, "This craftsman is not taking new requests right now."),
    ErrorCode("INVITATION_EXPIRED", 409, "The time to respond to this request has passed."),
    ErrorCode("QUOTE_EXPIRED", 409, "This quote is no longer valid. Ask the craftsman for a new version."),
    ErrorCode("MATERIAL_SOURCE_NOT_ALLOWED", 422, "This material source does not match the request's material mode."),
    # Phase 19: job lifecycle
    ErrorCode("DISPUTE_NOT_YET", 409, "It is too early to dispute this job. See opens_at."),
    ErrorCode("PAYMENT_EXCEEDS_TOTAL", 409, "The payments recorded would be more than the agreed total."),
    ErrorCode("JOB_RECORD_NOT_ALLOWED", 409, "This record cannot be added at this stage of the job."),
    # Phase 21: reviews and chat
    ErrorCode("REVIEW_NOT_ALLOWED", 409, "Only a completed job or product order can be reviewed."),
    ErrorCode("REVIEW_EXISTS", 409, "This job or order has already been reviewed."),
    ErrorCode("REPLY_EXISTS", 409, "This review already has a reply."),
    ErrorCode("CHAT_NOT_AVAILABLE", 409, "A conversation cannot be started about this item."),
    # Phase 23: extras
    ErrorCode("SAVED_LIMIT_REACHED", 409, "You have saved the maximum number of items. Remove some first."),
    ErrorCode("REPORT_NOT_ALLOWED", 409, "This cannot be reported."),
    ErrorCode("REPORT_EXISTS", 409, "You already have an open report about this."),
    ErrorCode("SOURCE_NOT_ALLOWED", 409, "This cannot be linked as the material source of a product."),
    # State machines
    ErrorCode("ILLEGAL_TRANSITION", 409, "This status change is not allowed."),
    # System settings
    ErrorCode("SETTING_NOT_FOUND", 404, "No system setting with this key exists."),
    ErrorCode("SETTING_VALUE_INVALID", 422, "The new value must keep the current type and cannot be negative."),
    # Admin analytics
    ErrorCode("PERIOD_INVALID", 422, "Choose a period whose end is on or after its start, at most three years long."),
]

ERROR_CODES: dict[str, ErrorCode] = {c.code: c for c in _CODES}


class AppError(Exception):
    """Raise this from any endpoint or service. The code must be in ERROR_CODES."""

    def __init__(self, code: str, message: str | None = None, details: dict[str, Any] | None = None,
                 headers: dict[str, str] | None = None):
        if code not in ERROR_CODES:
            raise ValueError(f"Unregistered error code: {code}")
        self.code = ERROR_CODES[code]
        self.message = message or self.code.message
        self.details = details
        self.headers = headers
        super().__init__(self.message)


def _body(code: str, message: str, details: Any = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


_HTTP_STATUS_TO_CODE = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "REQUEST_TOO_LARGE",
    429: "RATE_LIMITED",
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        body = _body(exc.code.code, exc.message, exc.details)
        return JSONResponse(status_code=exc.code.status, content=body, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        details = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        c = ERROR_CODES["VALIDATION_ERROR"]
        return JSONResponse(status_code=c.status, content=_body(c.code, c.message, {"errors": details}))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        code = _HTTP_STATUS_TO_CODE.get(exc.status_code, "INTERNAL_ERROR")
        c = ERROR_CODES[code]
        return JSONResponse(status_code=exc.status_code, content=_body(c.code, c.message))

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, __: Exception):
        c = ERROR_CODES["INTERNAL_ERROR"]
        return JSONResponse(status_code=c.status, content=_body(c.code, c.message))
