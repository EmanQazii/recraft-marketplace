"""Import every model here so Alembic autogenerate sees it. Groups follow section 2.6."""

from app.models.craftsman import CraftsmanTemplateRate, PortfolioItem, ServiceOffer
from app.models.identity import Address, AdminLog, CraftsmanProfile, CraftsmanSkill, SellerProfile
from app.models.jobs import (
    Job,
    JobHandover,
    JobPayment,
    JobSettlement,
    JobStatusHistory,
    Quote,
    QuoteLine,
    RequestHide,
    RequestInvitation,
    ServiceRequest,
)
from app.models.marketplace import Listing, ListingEvent, MaterialCategory, MaterialType
from app.models.media import Image
from app.models.orders import Order, OrderGroup, OrderItem, OrderStatusHistory, TransportArrangement
from app.models.preferences import BuyerPreferences
from app.models.products import Product, ProductMaterialSource
from app.models.system_setting import SystemSetting
from app.models.templates import (
    ListingTemplateLink,
    PlanRun,
    PriceBaseline,
    Template,
    TemplateCategory,
    TemplateExtra,
    TemplatePart,
)
from app.models.trust import (
    Conversation,
    ConversationParticipant,
    Dispute,
    Message,
    Notification,
    Report,
    Review,
    SavedItem,
)
from app.models.user import RefreshToken, User

__all__ = [
    "Address", "AdminLog", "BuyerPreferences", "Conversation", "ConversationParticipant", "CraftsmanProfile",
    "CraftsmanSkill", "CraftsmanTemplateRate", "Dispute", "Image", "Job", "JobHandover", "JobPayment",
    "JobSettlement",
    "JobStatusHistory", "Listing", "ListingEvent", "ListingTemplateLink", "MaterialCategory", "MaterialType",
    "Message", "Notification", "Order", "OrderGroup", "OrderItem", "OrderStatusHistory", "PlanRun",
    "PortfolioItem", "PriceBaseline", "Product", "ProductMaterialSource", "Quote", "QuoteLine", "RefreshToken",
    "Report", "RequestHide", "RequestInvitation", "Review", "SavedItem", "SellerProfile", "ServiceOffer",
    "ServiceRequest",
    "SystemSetting", "Template", "TemplateCategory", "TemplateExtra", "TemplatePart", "TransportArrangement",
    "User",
]
