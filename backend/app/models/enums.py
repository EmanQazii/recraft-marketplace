"""Every allowed value for text status/type columns. CHECK constraints are built from these
tuples, so the database and the code can never disagree (DB7)."""

PROFILE_STATUS = ("draft", "pending", "approved", "rejected", "suspended")
GRADES = ("A", "B", "C")  # E13
MATERIAL_KINDS = ("sheet", "lumber", "tile", "other")
LISTING_STATUS = ("draft", "pending_review", "active", "rejected", "sold_out", "archived")
LISTING_EVENT_TYPES = ("view", "status_change", "edit")
PRODUCT_STATUS = LISTING_STATUS
MODERATION_STATUS = ("pending", "approved", "rejected")
TEMPLATE_STATUS = ("draft", "published", "archived")
DIFFICULTY = ("easy", "medium", "hard")
BASELINE_UNITS = ("sheet", "piece", "metre", "kg", "litre", "pack", "sqft")
VERDICTS = ("feasible", "possible_with_extras", "not_feasible")  # E10
SERVICE_TYPES = ("workshop", "on_site")  # on_site reserved for later

ORDER_TYPES = ("material", "product")
ORDER_STATUS = (
    "placed", "fee_revised", "confirmed", "ready", "out_for_delivery", "completed",
    "rejected", "cancelled", "expired", "disputed", "settled",
)
DELIVERY_METHODS = ("pickup", "seller_delivery", "platform_arranged")  # C25
ACTOR_TYPES = ("buyer", "provider", "customer", "craftsman", "admin", "system")
TRANSPORT_STATUS = ("pending", "arranged", "in_transit", "delivered", "cancelled")

REQUEST_TYPES = ("template", "custom")  # C3
REQUEST_VISIBILITY = ("direct", "open")  # invited craftsmen, or a public job on the board
MATERIAL_MODES = ("buyer_supplies", "craftsman_sources", "mixed")  # C5
REQUEST_STATUS = ("open", "accepted", "cancelled", "expired", "closed")
INVITATION_STATUS = ("requested", "quoted", "declined", "expired", "closed", "accepted")
QUOTE_STATUS = ("active", "superseded", "accepted", "expired", "withdrawn", "closed")
QUOTE_LINE_TYPES = ("material", "labour", "delivery", "extra")
MATERIAL_SOURCES = ("customer", "craftsman", "marketplace")
JOB_STATUS = (
    "accepted", "materials_pending", "in_progress", "ready", "completed", "cancelled", "disputed", "settled",
)
LEG2_METHODS = ("collect", "craftsman_delivery")
PAYMENT_KINDS = ("advance", "final", "other")
HANDOVER_KINDS = ("material", "piece", "leftover")  # customer material in, the piece out, offcuts (C18)

DISPUTE_STATUS = ("open", "resolved")
DISPUTE_OUTCOMES = ("completed", "cancelled", "settled")  # C32
REPORT_TARGETS = ("listing", "product", "craftsman", "job", "user", "review")
REPORT_STATUS = ("open", "reviewed", "actioned", "dismissed")
CONVERSATION_CONTEXTS = ("order", "job", "listing", "request", "product")
NOTIFICATION_CHIPS = ("buying", "selling", "crafting", "general")
SAVED_ITEM_TYPES = ("listing", "template", "product", "craftsman")
