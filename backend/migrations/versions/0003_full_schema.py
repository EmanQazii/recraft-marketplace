"""full schema

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-28 18:56:50.452522
"""
import json

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects import postgresql

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


# Task 2.1 settings (v3.1), inserted only if missing so admin edits survive.
SEED = [
    ("request_response_hours", 48, "Hours a craftsman has to respond to a request (C37)"),
    ("quote_validity_hours", 72, "Hours a quote stays valid; a re-quote restarts it (C37)"),
    ("job_ready_reminder_days", 7, "Days after ready before both parties are reminded (C38)"),
    ("job_craftsman_dispute_days", 10, "Days after ready before the craftsman may open a dispute (C38)"),
    ("job_overdue_dispute_days", 3, "Days past the agreed date before the customer may dispute (C38)"),
    ("dispute_window_days", 3, "Days after completion in which a dispute can be opened (C32)"),
    ("max_open_requests", 3, "Max open job requests per user (C36)"),
    ("max_invitations_per_request", 3, "Craftsmen invited per request (C13)"),
    ("product_category_whitelist", [], "Template category slugs allowed for finished products (C20)"),
    ("what_can_i_build_radius_km", 25, "Radius for What can I build? (C16)"),
    ("savings_verified", False, "Show savings only after the baseline is validated with real shop prices (DB9)"),
]

# Every table that has updated_at gets a trigger so raw SQL updates keep it current (DB7).
UPDATED_AT_TABLES = [
    "system_settings", "users", "buyer_preferences", "addresses", "seller_profiles", "craftsman_profiles",
    "material_categories", "material_types", "listings", "template_categories", "templates", "price_baseline",
    "portfolio_items", "craftsman_template_rates", "service_offers", "products", "orders",
    "transport_arrangements", "service_requests", "request_invitations", "jobs", "disputes", "reviews", "reports",
]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table('conversations',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('context_type', sa.String(length=20), nullable=False),
    sa.Column('context_id', sa.BigInteger(), nullable=False),
    sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("context_type IN ('order', 'job', 'listing', 'request', 'product')", name=op.f('ck_conversations_context_type')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_conversations'))
    )
    op.create_index('ix_conversations_context', 'conversations', ['context_type', 'context_id'], unique=False)
    op.create_table('material_categories',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('slug', sa.String(length=60), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind IN ('sheet', 'lumber', 'tile', 'other')", name=op.f('ck_material_categories_kind')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_material_categories')),
    sa.UniqueConstraint('slug', name=op.f('uq_material_categories_slug'))
    )
    op.create_table('template_categories',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('slug', sa.String(length=60), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_categories')),
    sa.UniqueConstraint('slug', name=op.f('uq_template_categories_slug'))
    )
    op.create_table('addresses',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('label', sa.String(length=50), nullable=False),
    sa.Column('address_line', sa.Text(), nullable=False),
    sa.Column('city', sa.String(length=80), nullable=True),
    sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('is_default', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_addresses_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_addresses'))
    )
    op.create_index('ix_addresses_location_gist', 'addresses', ['location'], unique=False, postgresql_using='gist')
    op.create_index(op.f('ix_addresses_user_id'), 'addresses', ['user_id'], unique=False)
    op.create_index('uq_addresses_one_default', 'addresses', ['user_id'], unique=True, postgresql_where=sa.text('is_default'))
    op.create_table('admin_logs',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('admin_id', sa.BigInteger(), nullable=False),
    sa.Column('action', sa.String(length=60), nullable=False),
    sa.Column('entity_type', sa.String(length=40), nullable=False),
    sa.Column('entity_id', sa.BigInteger(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['admin_id'], ['users.id'], name=op.f('fk_admin_logs_admin_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_admin_logs'))
    )
    op.create_index(op.f('ix_admin_logs_admin_id'), 'admin_logs', ['admin_id'], unique=False)
    op.create_index('ix_admin_logs_entity', 'admin_logs', ['entity_type', 'entity_id'], unique=False)
    op.create_table('conversation_participants',
    sa.Column('conversation_id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('last_read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], name=op.f('fk_conversation_participants_conversation_id_conversations'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_conversation_participants_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('conversation_id', 'user_id', name=op.f('pk_conversation_participants'))
    )
    op.create_index(op.f('ix_conversation_participants_user_id'), 'conversation_participants', ['user_id'], unique=False)
    op.create_table('craftsman_profiles',
    sa.Column('display_name', sa.String(length=120), nullable=False),
    sa.Column('bio', sa.Text(), nullable=True),
    sa.Column('years_experience', sa.Integer(), nullable=True),
    sa.Column('is_available', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('rating_avg', sa.Numeric(precision=3, scale=2), nullable=True),
    sa.Column('rating_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
    sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('address_text', sa.Text(), nullable=True),
    sa.Column('city', sa.String(length=80), nullable=True),
    sa.Column('offers_delivery', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('delivery_radius_km', sa.Integer(), nullable=True),
    sa.Column('delivery_base_fee', sa.Integer(), nullable=True),
    sa.Column('delivery_fee_per_km', sa.Integer(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('suspended_reason', sa.Text(), nullable=True),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('reviewed_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'pending', 'approved', 'rejected', 'suspended')", name=op.f('ck_craftsman_profiles_status')),
    sa.CheckConstraint('(delivery_base_fee IS NULL OR delivery_base_fee >= 0) AND (delivery_fee_per_km IS NULL OR delivery_fee_per_km >= 0)', name=op.f('ck_craftsman_profiles_delivery_fees_positive')),
    sa.CheckConstraint('delivery_radius_km IS NULL OR delivery_radius_km > 0', name=op.f('ck_craftsman_profiles_delivery_radius_positive')),
    sa.CheckConstraint('rating_count >= 0', name=op.f('ck_craftsman_profiles_rating_count_positive')),
    sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], name=op.f('fk_craftsman_profiles_reviewed_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_craftsman_profiles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_craftsman_profiles')),
    sa.UniqueConstraint('user_id', name=op.f('uq_craftsman_profiles_user_id'))
    )
    op.create_index('ix_craftsman_profiles_location_gist', 'craftsman_profiles', ['location'], unique=False, postgresql_using='gist')
    op.create_index('ix_craftsman_profiles_status', 'craftsman_profiles', ['status'], unique=False)
    op.create_table('material_types',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('slug', sa.String(length=60), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('density_kg_m3', sa.Integer(), nullable=True),
    sa.Column('has_grain', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('density_kg_m3 IS NULL OR density_kg_m3 > 0', name=op.f('ck_material_types_density_positive')),
    sa.ForeignKeyConstraint(['category_id'], ['material_categories.id'], name=op.f('fk_material_types_category_id_material_categories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_material_types')),
    sa.UniqueConstraint('slug', name=op.f('uq_material_types_slug'))
    )
    op.create_index(op.f('ix_material_types_category_id'), 'material_types', ['category_id'], unique=False)
    op.create_table('messages',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('conversation_id', sa.BigInteger(), nullable=False),
    sa.Column('sender_id', sa.BigInteger(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('char_length(body) BETWEEN 1 AND 2000', name=op.f('ck_messages_body_length')),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], name=op.f('fk_messages_conversation_id_conversations'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], name=op.f('fk_messages_sender_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_messages'))
    )
    op.create_index('ix_messages_conversation_id', 'messages', ['conversation_id', 'id'], unique=False)
    op.create_table('notifications',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('type', sa.String(length=60), nullable=False),
    sa.Column('chip', sa.String(length=10), server_default='general', nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('body', sa.Text(), nullable=True),
    sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("chip IN ('buying', 'selling', 'crafting', 'general')", name=op.f('ck_notifications_chip')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notifications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications'))
    )
    op.create_index('ix_notifications_user_created', 'notifications', ['user_id', 'created_at'], unique=False)
    op.create_index('ix_notifications_user_unread', 'notifications', ['user_id', 'created_at'], unique=False, postgresql_where=sa.text('read_at IS NULL'))
    op.create_table('reports',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('reporter_id', sa.BigInteger(), nullable=False),
    sa.Column('target_type', sa.String(length=20), nullable=False),
    sa.Column('target_id', sa.BigInteger(), nullable=False),
    sa.Column('reason', sa.String(length=60), nullable=False),
    sa.Column('details', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='open', nullable=False),
    sa.Column('handled_by', sa.BigInteger(), nullable=True),
    sa.Column('handled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('open', 'reviewed', 'actioned', 'dismissed')", name=op.f('ck_reports_status')),
    sa.CheckConstraint("target_type IN ('listing', 'product', 'craftsman', 'job', 'user', 'review')", name=op.f('ck_reports_target_type')),
    sa.ForeignKeyConstraint(['handled_by'], ['users.id'], name=op.f('fk_reports_handled_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['reporter_id'], ['users.id'], name=op.f('fk_reports_reporter_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports'))
    )
    op.create_index('ix_reports_open', 'reports', ['created_at'], unique=False, postgresql_where=sa.text("status = 'open'"))
    op.create_index('ix_reports_target', 'reports', ['target_type', 'target_id'], unique=False)
    op.create_table('saved_items',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('item_type', sa.String(length=20), nullable=False),
    sa.Column('item_id', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("item_type IN ('listing', 'template', 'product', 'craftsman')", name=op.f('ck_saved_items_item_type')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_saved_items_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_saved_items')),
    sa.UniqueConstraint('user_id', 'item_type', 'item_id', name='uq_saved_items_user_item')
    )
    op.create_table('seller_profiles',
    sa.Column('business_name', sa.String(length=120), nullable=False),
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
    sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('address_text', sa.Text(), nullable=True),
    sa.Column('city', sa.String(length=80), nullable=True),
    sa.Column('offers_delivery', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('delivery_radius_km', sa.Integer(), nullable=True),
    sa.Column('delivery_base_fee', sa.Integer(), nullable=True),
    sa.Column('delivery_fee_per_km', sa.Integer(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('suspended_reason', sa.Text(), nullable=True),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('reviewed_by', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'pending', 'approved', 'rejected', 'suspended')", name=op.f('ck_seller_profiles_status')),
    sa.CheckConstraint('(delivery_base_fee IS NULL OR delivery_base_fee >= 0) AND (delivery_fee_per_km IS NULL OR delivery_fee_per_km >= 0)', name=op.f('ck_seller_profiles_delivery_fees_positive')),
    sa.CheckConstraint('delivery_radius_km IS NULL OR delivery_radius_km > 0', name=op.f('ck_seller_profiles_delivery_radius_positive')),
    sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], name=op.f('fk_seller_profiles_reviewed_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_seller_profiles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_seller_profiles')),
    sa.UniqueConstraint('user_id', name=op.f('uq_seller_profiles_user_id'))
    )
    op.create_index('ix_seller_profiles_location_gist', 'seller_profiles', ['location'], unique=False, postgresql_using='gist')
    op.create_index('ix_seller_profiles_status', 'seller_profiles', ['status'], unique=False)
    op.create_table('templates',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('slug', sa.String(length=80), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('difficulty', sa.String(length=10), server_default='easy', nullable=False),
    sa.Column('parameters', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('steps', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('tags', postgresql.ARRAY(sa.Text()), server_default='{}', nullable=False),
    sa.Column('cover_image_url', sa.String(length=255), nullable=True),
    sa.Column('est_hours', sa.Numeric(precision=4, scale=1), nullable=True),
    sa.Column('safety_note', sa.Text(), server_default='Not yet reviewed by a professional. Build at your own risk.', nullable=False),
    sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
    sa.Column('source_hash', sa.String(length=64), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name=op.f('ck_templates_difficulty')),
    sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name=op.f('ck_templates_status')),
    sa.ForeignKeyConstraint(['category_id'], ['template_categories.id'], name=op.f('fk_templates_category_id_template_categories'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_templates')),
    sa.UniqueConstraint('slug', name=op.f('uq_templates_slug'))
    )
    op.create_index(op.f('ix_templates_category_id'), 'templates', ['category_id'], unique=False)
    op.create_table('craftsman_skills',
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['template_categories.id'], name=op.f('fk_craftsman_skills_category_id_template_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_craftsman_skills_craftsman_id_craftsman_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('craftsman_id', 'category_id', name=op.f('pk_craftsman_skills'))
    )
    op.create_index(op.f('ix_craftsman_skills_category_id'), 'craftsman_skills', ['category_id'], unique=False)
    op.create_table('craftsman_template_rates',
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=False),
    sa.Column('labour_fee', sa.Integer(), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('labour_fee >= 0', name=op.f('ck_craftsman_template_rates_fee_non_negative')),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_craftsman_template_rates_craftsman_id_craftsman_profiles'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_craftsman_template_rates_template_id_templates'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('craftsman_id', 'template_id', name=op.f('pk_craftsman_template_rates'))
    )
    op.create_index(op.f('ix_craftsman_template_rates_template_id'), 'craftsman_template_rates', ['template_id'], unique=False)
    op.create_table('listings',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('seller_id', sa.BigInteger(), nullable=False),
    sa.Column('material_type_id', sa.BigInteger(), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('length_mm', sa.Integer(), nullable=False),
    sa.Column('width_mm', sa.Integer(), nullable=False),
    sa.Column('thickness_mm', sa.Integer(), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('grade', sa.String(length=1), nullable=False),
    sa.Column('colour', sa.String(length=40), nullable=True),
    sa.Column('finish', sa.String(length=40), nullable=True),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.Column('weight_override_kg', sa.Numeric(precision=8, scale=2), nullable=True),
    sa.Column('delivery_available', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('is_seeded', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('search_vector', postgresql.TSVECTOR(), sa.Computed("setweight(to_tsvector('english', coalesce(title, '')), 'A') || setweight(to_tsvector('english', coalesce(description, '')), 'B') || setweight(to_tsvector('english', coalesce(colour, '') || ' ' || coalesce(finish, '')), 'C')", persisted=True), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("grade IN ('A', 'B', 'C')", name=op.f('ck_listings_grade')),
    sa.CheckConstraint("status IN ('draft', 'pending_review', 'active', 'rejected', 'sold_out', 'archived')", name=op.f('ck_listings_status')),
    sa.CheckConstraint('length_mm > 0 AND width_mm > 0 AND thickness_mm > 0', name=op.f('ck_listings_dimensions_positive')),
    sa.CheckConstraint('price >= 0', name=op.f('ck_listings_price_non_negative')),
    sa.CheckConstraint('quantity >= 0', name=op.f('ck_listings_quantity_non_negative')),
    sa.CheckConstraint('weight_override_kg IS NULL OR weight_override_kg > 0', name=op.f('ck_listings_weight_positive')),
    sa.ForeignKeyConstraint(['material_type_id'], ['material_types.id'], name=op.f('fk_listings_material_type_id_material_types'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['seller_id'], ['seller_profiles.id'], name=op.f('fk_listings_seller_id_seller_profiles'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_listings'))
    )
    op.create_index('ix_listings_active_type_thickness', 'listings', ['material_type_id', 'thickness_mm'], unique=False, postgresql_where=sa.text("status = 'active'"))
    op.create_index('ix_listings_location_gist', 'listings', ['location'], unique=False, postgresql_using='gist')
    op.create_index(op.f('ix_listings_material_type_id'), 'listings', ['material_type_id'], unique=False)
    op.create_index('ix_listings_search_vector', 'listings', ['search_vector'], unique=False, postgresql_using='gin')
    op.create_index(op.f('ix_listings_seller_id'), 'listings', ['seller_id'], unique=False)
    op.create_table('plan_runs',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=False),
    sa.Column('params', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
    sa.Column('destination', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('destination_craftsman_id', sa.BigInteger(), nullable=True),
    sa.Column('budget', sa.Integer(), nullable=True),
    sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('verdict', sa.String(length=25), nullable=False),
    sa.Column('over_budget', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('seller_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('material_cost', sa.Integer(), server_default='0', nullable=False),
    sa.Column('extras_cost', sa.Integer(), server_default='0', nullable=False),
    sa.Column('delivery_cost', sa.Integer(), server_default='0', nullable=False),
    sa.Column('total_cost', sa.Integer(), server_default='0', nullable=False),
    sa.Column('new_equivalent_cost', sa.Integer(), nullable=True),
    sa.Column('savings_amount', sa.Integer(), nullable=True),
    sa.Column('savings_pct', sa.Numeric(precision=5, scale=2), nullable=True),
    sa.Column('listing_ids', postgresql.ARRAY(sa.BigInteger()), server_default='{}', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("verdict IN ('feasible', 'possible_with_extras', 'not_feasible')", name=op.f('ck_plan_runs_verdict')),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_plan_runs_quantity_positive')),
    sa.ForeignKeyConstraint(['destination_craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_plan_runs_destination_craftsman_id_craftsman_profiles'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_plan_runs_template_id_templates'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_plan_runs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_runs'))
    )
    op.create_index('ix_plan_runs_destination_gist', 'plan_runs', ['destination'], unique=False, postgresql_using='gist')
    op.create_index(op.f('ix_plan_runs_template_id'), 'plan_runs', ['template_id'], unique=False)
    op.create_index('ix_plan_runs_user_created', 'plan_runs', ['user_id', 'created_at'], unique=False)
    op.create_table('portfolio_items',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='pending', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name=op.f('ck_portfolio_items_status')),
    sa.ForeignKeyConstraint(['category_id'], ['template_categories.id'], name=op.f('fk_portfolio_items_category_id_template_categories'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_portfolio_items_craftsman_id_craftsman_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portfolio_items'))
    )
    op.create_index(op.f('ix_portfolio_items_craftsman_id'), 'portfolio_items', ['craftsman_id'], unique=False)
    op.create_table('price_baseline',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('key', sa.String(length=80), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('material_type_id', sa.BigInteger(), nullable=True),
    sa.Column('thickness_mm', sa.Integer(), nullable=True),
    sa.Column('unit', sa.String(length=10), nullable=False),
    sa.Column('unit_price', sa.Integer(), nullable=False),
    sa.Column('sheet_length_mm', sa.Integer(), nullable=True),
    sa.Column('sheet_width_mm', sa.Integer(), nullable=True),
    sa.Column('is_verified', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('source', sa.Text(), nullable=True),
    sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("unit IN ('sheet', 'piece', 'metre', 'kg', 'litre', 'pack', 'sqft')", name=op.f('ck_price_baseline_unit')),
    sa.CheckConstraint('(sheet_length_mm IS NULL) = (sheet_width_mm IS NULL)', name=op.f('ck_price_baseline_sheet_dimensions_together')),
    sa.CheckConstraint('unit_price >= 0', name=op.f('ck_price_baseline_price_non_negative')),
    sa.ForeignKeyConstraint(['material_type_id'], ['material_types.id'], name=op.f('fk_price_baseline_material_type_id_material_types'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_price_baseline')),
    sa.UniqueConstraint('key', name=op.f('uq_price_baseline_key'))
    )
    op.create_index(op.f('ix_price_baseline_material_type_id'), 'price_baseline', ['material_type_id'], unique=False)
    op.create_table('products',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('price', sa.Integer(), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
    sa.Column('length_mm', sa.Integer(), nullable=True),
    sa.Column('width_mm', sa.Integer(), nullable=True),
    sa.Column('height_mm', sa.Integer(), nullable=True),
    sa.Column('weight_kg', sa.Numeric(precision=8, scale=2), nullable=True),
    sa.Column('delivery_available', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('rating_avg', sa.Numeric(precision=3, scale=2), nullable=True),
    sa.Column('rating_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('is_seeded', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('search_vector', postgresql.TSVECTOR(), sa.Computed("setweight(to_tsvector('english', coalesce(title, '')), 'A') || setweight(to_tsvector('english', coalesce(description, '')), 'B')", persisted=True), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'pending_review', 'active', 'rejected', 'sold_out', 'archived')", name=op.f('ck_products_status')),
    sa.CheckConstraint('price >= 0', name=op.f('ck_products_price_non_negative')),
    sa.CheckConstraint('quantity >= 0', name=op.f('ck_products_quantity_non_negative')),
    sa.CheckConstraint('rating_count >= 0', name=op.f('ck_products_rating_count_positive')),
    sa.ForeignKeyConstraint(['category_id'], ['template_categories.id'], name=op.f('fk_products_category_id_template_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_products_craftsman_id_craftsman_profiles'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_products'))
    )
    op.create_index('ix_products_active_category', 'products', ['category_id'], unique=False, postgresql_where=sa.text("status = 'active'"))
    op.create_index(op.f('ix_products_craftsman_id'), 'products', ['craftsman_id'], unique=False)
    op.create_index('ix_products_location_gist', 'products', ['location'], unique=False, postgresql_using='gist')
    op.create_index('ix_products_search_vector', 'products', ['search_vector'], unique=False, postgresql_using='gin')
    op.create_table('service_offers',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('category_id', sa.BigInteger(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('service_type', sa.String(length=20), server_default='workshop', nullable=False),
    sa.Column('base_price', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("service_type IN ('workshop', 'on_site')", name=op.f('ck_service_offers_service_type')),
    sa.CheckConstraint('base_price IS NULL OR base_price >= 0', name=op.f('ck_service_offers_price_non_negative')),
    sa.ForeignKeyConstraint(['category_id'], ['template_categories.id'], name=op.f('fk_service_offers_category_id_template_categories'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_service_offers_craftsman_id_craftsman_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_service_offers'))
    )
    op.create_index(op.f('ix_service_offers_craftsman_id'), 'service_offers', ['craftsman_id'], unique=False)
    op.create_table('template_parts',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=False),
    sa.Column('key', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('material_category_id', sa.BigInteger(), nullable=False),
    sa.Column('allowed_material_types', postgresql.ARRAY(sa.Text()), server_default='{}', nullable=False),
    sa.Column('thickness_mm', sa.Integer(), nullable=False),
    sa.Column('length_formula', sa.String(length=120), nullable=False),
    sa.Column('width_formula', sa.String(length=120), nullable=False),
    sa.Column('quantity', sa.Integer(), server_default='1', nullable=False),
    sa.Column('grain_along_length', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('min_condition', sa.String(length=1), server_default='C', nullable=False),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint("min_condition IN ('A', 'B', 'C')", name=op.f('ck_template_parts_min_condition')),
    sa.CheckConstraint('char_length(length_formula) <= 120 AND char_length(width_formula) <= 120', name=op.f('ck_template_parts_formula_length')),
    sa.CheckConstraint('quantity > 0 AND thickness_mm > 0', name=op.f('ck_template_parts_positive')),
    sa.ForeignKeyConstraint(['material_category_id'], ['material_categories.id'], name=op.f('fk_template_parts_material_category_id_material_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_template_parts_template_id_templates'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_parts')),
    sa.UniqueConstraint('template_id', 'key', name='uq_template_parts_template_key')
    )
    op.create_table('listing_events',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=True),
    sa.Column('event_type', sa.String(length=20), nullable=False),
    sa.Column('from_status', sa.String(length=20), nullable=True),
    sa.Column('to_status', sa.String(length=20), nullable=True),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("event_type IN ('view', 'status_change', 'edit')", name=op.f('ck_listing_events_event_type')),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_listing_events_listing_id_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_listing_events_user_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_listing_events'))
    )
    op.create_index('ix_listing_events_listing_created', 'listing_events', ['listing_id', 'created_at'], unique=False)
    op.create_table('listing_template_links',
    sa.Column('listing_id', sa.BigInteger(), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=False),
    sa.Column('refreshed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_listing_template_links_listing_id_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_listing_template_links_template_id_templates'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('listing_id', 'template_id', name=op.f('pk_listing_template_links'))
    )
    op.create_index(op.f('ix_listing_template_links_template_id'), 'listing_template_links', ['template_id'], unique=False)
    op.create_table('order_groups',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('buyer_id', sa.BigInteger(), nullable=False),
    sa.Column('plan_run_id', sa.BigInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['buyer_id'], ['users.id'], name=op.f('fk_order_groups_buyer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['plan_run_id'], ['plan_runs.id'], name=op.f('fk_order_groups_plan_run_id_plan_runs'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_order_groups'))
    )
    op.create_index(op.f('ix_order_groups_buyer_id'), 'order_groups', ['buyer_id'], unique=False)
    op.create_table('service_requests',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=False),
    sa.Column('request_type', sa.String(length=10), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=True),
    sa.Column('plan_run_id', sa.BigInteger(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('sizes', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('material_mode', sa.String(length=20), nullable=False),
    sa.Column('budget', sa.Integer(), nullable=True),
    sa.Column('delivery_location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('delivery_address', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='open', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(request_type = 'template' AND plan_run_id IS NOT NULL AND template_id IS NOT NULL) OR (request_type = 'custom' AND description IS NOT NULL)", name=op.f('ck_service_requests_type_fields')),
    sa.CheckConstraint("material_mode IN ('buyer_supplies', 'craftsman_sources', 'mixed')", name=op.f('ck_service_requests_material_mode')),
    sa.CheckConstraint("request_type IN ('template', 'custom')", name=op.f('ck_service_requests_request_type')),
    sa.CheckConstraint("status IN ('open', 'accepted', 'cancelled', 'expired', 'closed')", name=op.f('ck_service_requests_status')),
    sa.ForeignKeyConstraint(['customer_id'], ['users.id'], name=op.f('fk_service_requests_customer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['plan_run_id'], ['plan_runs.id'], name=op.f('fk_service_requests_plan_run_id_plan_runs'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_service_requests_template_id_templates'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_service_requests'))
    )
    op.create_index('ix_service_requests_customer_status', 'service_requests', ['customer_id', 'status'], unique=False)
    op.create_index('ix_service_requests_delivery_location_gist', 'service_requests', ['delivery_location'], unique=False, postgresql_using='gist')
    op.create_table('template_extras',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('template_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('baseline_id', sa.BigInteger(), nullable=True),
    sa.Column('quantity', sa.Numeric(precision=8, scale=2), server_default='1', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_template_extras_quantity_positive')),
    sa.ForeignKeyConstraint(['baseline_id'], ['price_baseline.id'], name=op.f('fk_template_extras_baseline_id_price_baseline'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_template_extras_template_id_templates'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_extras'))
    )
    op.create_index(op.f('ix_template_extras_template_id'), 'template_extras', ['template_id'], unique=False)
    op.create_table('images',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('listing_id', sa.BigInteger(), nullable=True),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('portfolio_item_id', sa.BigInteger(), nullable=True),
    sa.Column('request_id', sa.BigInteger(), nullable=True),
    sa.Column('uploaded_by', sa.BigInteger(), nullable=True),
    sa.Column('storage_key', sa.String(length=255), nullable=False),
    sa.Column('thumb_key', sa.String(length=255), nullable=False),
    sa.Column('content_type', sa.String(length=50), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('width', sa.Integer(), nullable=False),
    sa.Column('height', sa.Integer(), nullable=False),
    sa.Column('is_primary', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('num_nonnulls(listing_id, product_id, portfolio_item_id, request_id) = 1', name=op.f('ck_images_exactly_one_owner')),
    sa.CheckConstraint('size_bytes > 0 AND width > 0 AND height > 0', name=op.f('ck_images_metadata_positive')),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_images_listing_id_listings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portfolio_item_id'], ['portfolio_items.id'], name=op.f('fk_images_portfolio_item_id_portfolio_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_images_product_id_products'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['request_id'], ['service_requests.id'], name=op.f('fk_images_request_id_service_requests'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_images_uploaded_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_images')),
    sa.UniqueConstraint('storage_key', name=op.f('uq_images_storage_key'))
    )
    op.create_index(op.f('ix_images_listing_id'), 'images', ['listing_id'], unique=False)
    op.create_index(op.f('ix_images_portfolio_item_id'), 'images', ['portfolio_item_id'], unique=False)
    op.create_index(op.f('ix_images_product_id'), 'images', ['product_id'], unique=False)
    op.create_index(op.f('ix_images_request_id'), 'images', ['request_id'], unique=False)
    op.create_index('uq_images_primary_listing_id', 'images', ['listing_id'], unique=True, postgresql_where=sa.text('is_primary AND listing_id IS NOT NULL'))
    op.create_index('uq_images_primary_portfolio_item_id', 'images', ['portfolio_item_id'], unique=True, postgresql_where=sa.text('is_primary AND portfolio_item_id IS NOT NULL'))
    op.create_index('uq_images_primary_product_id', 'images', ['product_id'], unique=True, postgresql_where=sa.text('is_primary AND product_id IS NOT NULL'))
    op.create_index('uq_images_primary_request_id', 'images', ['request_id'], unique=True, postgresql_where=sa.text('is_primary AND request_id IS NOT NULL'))
    op.create_table('request_invitations',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('request_id', sa.BigInteger(), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.String(length=20), server_default='requested', nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('responded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('decline_reason', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('requested', 'quoted', 'declined', 'expired', 'closed', 'accepted')", name=op.f('ck_request_invitations_status')),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_request_invitations_craftsman_id_craftsman_profiles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['request_id'], ['service_requests.id'], name=op.f('fk_request_invitations_request_id_service_requests'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_request_invitations')),
    sa.UniqueConstraint('request_id', 'craftsman_id', name='uq_request_invitations_request_craftsman')
    )
    op.create_index(op.f('ix_request_invitations_craftsman_id'), 'request_invitations', ['craftsman_id'], unique=False)
    op.create_index(op.f('ix_request_invitations_request_id'), 'request_invitations', ['request_id'], unique=False)
    op.create_index('ix_request_invitations_status_expires', 'request_invitations', ['status', 'expires_at'], unique=False)
    op.create_table('quotes',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('invitation_id', sa.BigInteger(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('labour_fee', sa.Integer(), nullable=False),
    sa.Column('material_estimate', sa.Integer(), server_default='0', nullable=False),
    sa.Column('delivery_fee', sa.Integer(), server_default='0', nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('timeline_days', sa.Integer(), nullable=False),
    sa.Column('valid_until', sa.DateTime(timezone=True), nullable=False),
    sa.Column('leg2_method', sa.String(length=20), server_default='collect', nullable=False),
    sa.Column('offcut_relist_consent', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='active', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("leg2_method IN ('collect', 'craftsman_delivery')", name=op.f('ck_quotes_leg2_method')),
    sa.CheckConstraint("status IN ('active', 'superseded', 'accepted', 'expired', 'withdrawn', 'closed')", name=op.f('ck_quotes_status')),
    sa.CheckConstraint('labour_fee >= 0 AND material_estimate >= 0 AND delivery_fee >= 0 AND total = labour_fee + material_estimate + delivery_fee', name=op.f('ck_quotes_amounts')),
    sa.CheckConstraint('version > 0', name=op.f('ck_quotes_version_positive')),
    sa.ForeignKeyConstraint(['invitation_id'], ['request_invitations.id'], name=op.f('fk_quotes_invitation_id_request_invitations'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_quotes')),
    sa.UniqueConstraint('invitation_id', 'version', name='uq_quotes_invitation_version')
    )
    op.create_index('uq_quotes_one_active', 'quotes', ['invitation_id'], unique=True, postgresql_where=sa.text("status = 'active'"))
    op.create_table('jobs',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('request_id', sa.BigInteger(), nullable=False),
    sa.Column('quote_id', sa.BigInteger(), nullable=False),
    sa.Column('customer_id', sa.BigInteger(), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('plan_run_id', sa.BigInteger(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='accepted', nullable=False),
    sa.Column('agreed_total', sa.Integer(), nullable=False),
    sa.Column('advance_amount', sa.Integer(), server_default='0', nullable=False),
    sa.Column('advance_received', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('final_received', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('leg2_method', sa.String(length=20), server_default='collect', nullable=False),
    sa.Column('agreed_date', sa.Date(), nullable=True),
    sa.Column('offcut_relist_consent', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ready_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ready_reminder_sent_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("leg2_method IN ('collect', 'craftsman_delivery')", name=op.f('ck_jobs_leg2_method')),
    sa.CheckConstraint("status IN ('accepted', 'materials_pending', 'in_progress', 'ready', 'completed', 'cancelled', 'disputed', 'settled')", name=op.f('ck_jobs_status')),
    sa.CheckConstraint('agreed_total >= 0 AND advance_amount >= 0 AND advance_amount <= agreed_total', name=op.f('ck_jobs_amounts')),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_jobs_craftsman_id_craftsman_profiles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['customer_id'], ['users.id'], name=op.f('fk_jobs_customer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['plan_run_id'], ['plan_runs.id'], name=op.f('fk_jobs_plan_run_id_plan_runs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['quote_id'], ['quotes.id'], name=op.f('fk_jobs_quote_id_quotes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['request_id'], ['service_requests.id'], name=op.f('fk_jobs_request_id_service_requests'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_jobs')),
    sa.UniqueConstraint('quote_id', name=op.f('uq_jobs_quote_id')),
    sa.UniqueConstraint('request_id', name=op.f('uq_jobs_request_id'))
    )
    op.create_index(op.f('ix_jobs_craftsman_id'), 'jobs', ['craftsman_id'], unique=False)
    op.create_index(op.f('ix_jobs_customer_id'), 'jobs', ['customer_id'], unique=False)
    op.create_index('ix_jobs_status', 'jobs', ['status'], unique=False)
    op.create_table('quote_lines',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('quote_id', sa.BigInteger(), nullable=False),
    sa.Column('line_type', sa.String(length=10), nullable=False),
    sa.Column('part_key', sa.String(length=40), nullable=True),
    sa.Column('description', sa.String(length=200), nullable=False),
    sa.Column('material_source', sa.String(length=20), nullable=True),
    sa.Column('listing_id', sa.BigInteger(), nullable=True),
    sa.Column('quantity', sa.Numeric(precision=8, scale=2), server_default='1', nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.CheckConstraint("line_type <> 'material' OR material_source IS NOT NULL", name=op.f('ck_quote_lines_material_has_source')),
    sa.CheckConstraint("line_type IN ('material', 'labour', 'delivery', 'extra')", name=op.f('ck_quote_lines_line_type')),
    sa.CheckConstraint("material_source IS DISTINCT FROM 'marketplace' OR listing_id IS NOT NULL", name=op.f('ck_quote_lines_marketplace_listing')),
    sa.CheckConstraint("material_source IS NULL OR material_source IN ('customer', 'craftsman', 'marketplace')", name=op.f('ck_quote_lines_material_source')),
    sa.CheckConstraint('amount >= 0', name=op.f('ck_quote_lines_amount_non_negative')),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_quote_lines_listing_id_listings'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['quote_id'], ['quotes.id'], name=op.f('fk_quote_lines_quote_id_quotes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_quote_lines'))
    )
    op.create_index(op.f('ix_quote_lines_quote_id'), 'quote_lines', ['quote_id'], unique=False)
    op.create_table('job_payments',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('job_id', sa.BigInteger(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.Column('recorded_by', sa.BigInteger(), nullable=False),
    sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind IN ('advance', 'final', 'other')", name=op.f('ck_job_payments_kind')),
    sa.CheckConstraint('amount > 0', name=op.f('ck_job_payments_amount_positive')),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_job_payments_job_id_jobs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['recorded_by'], ['users.id'], name=op.f('fk_job_payments_recorded_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_payments'))
    )
    op.create_index(op.f('ix_job_payments_job_id'), 'job_payments', ['job_id'], unique=False)
    op.create_table('job_settlements',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('job_id', sa.BigInteger(), nullable=False),
    sa.Column('materials_spent', sa.Integer(), server_default='0', nullable=False),
    sa.Column('refund_amount', sa.Integer(), server_default='0', nullable=False),
    sa.Column('leftover_handling', sa.Text(), nullable=True),
    sa.Column('note', sa.Text(), nullable=False),
    sa.Column('recorded_by', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('materials_spent >= 0 AND refund_amount >= 0', name=op.f('ck_job_settlements_amounts_non_negative')),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_job_settlements_job_id_jobs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['recorded_by'], ['users.id'], name=op.f('fk_job_settlements_recorded_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_settlements')),
    sa.UniqueConstraint('job_id', name=op.f('uq_job_settlements_job_id'))
    )
    op.create_table('job_status_history',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('job_id', sa.BigInteger(), nullable=False),
    sa.Column('from_status', sa.String(length=20), nullable=True),
    sa.Column('to_status', sa.String(length=20), nullable=False),
    sa.Column('actor_type', sa.String(length=20), nullable=False),
    sa.Column('actor_id', sa.BigInteger(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("actor_type IN ('buyer', 'provider', 'customer', 'craftsman', 'admin', 'system')", name=op.f('ck_job_status_history_actor_type')),
    sa.CheckConstraint("to_status IN ('accepted', 'materials_pending', 'in_progress', 'ready', 'completed', 'cancelled', 'disputed', 'settled')", name=op.f('ck_job_status_history_to_status')),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name=op.f('fk_job_status_history_actor_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_job_status_history_job_id_jobs'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_job_status_history'))
    )
    op.create_index('ix_job_status_history_job', 'job_status_history', ['job_id', 'created_at'], unique=False)
    op.create_table('orders',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('group_id', sa.BigInteger(), nullable=True),
    sa.Column('order_type', sa.String(length=10), nullable=False),
    sa.Column('buyer_id', sa.BigInteger(), nullable=False),
    sa.Column('payer_id', sa.BigInteger(), nullable=False),
    sa.Column('seller_id', sa.BigInteger(), nullable=True),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=True),
    sa.Column('job_id', sa.BigInteger(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='placed', nullable=False),
    sa.Column('delivery_method', sa.String(length=20), nullable=False),
    sa.Column('suggested_fee', sa.Integer(), nullable=True),
    sa.Column('delivery_fee', sa.Integer(), server_default='0', nullable=False),
    sa.Column('previous_fee', sa.Integer(), nullable=True),
    sa.Column('is_arranged', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('ship_to_location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True),
    sa.Column('ship_to_address', sa.Text(), nullable=True),
    sa.Column('ship_to_address_id', sa.BigInteger(), nullable=True),
    sa.Column('distance_km', sa.Numeric(precision=7, scale=2), nullable=True),
    sa.Column('weight_kg', sa.Numeric(precision=9, scale=2), nullable=True),
    sa.Column('transport_class', sa.String(length=20), nullable=True),
    sa.Column('items_total', sa.Integer(), nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancel_reason', sa.Text(), nullable=True),
    sa.Column('buyer_note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(order_type = 'material' AND seller_id IS NOT NULL AND craftsman_id IS NULL) OR (order_type = 'product' AND craftsman_id IS NOT NULL AND seller_id IS NULL)", name=op.f('ck_orders_provider_matches_type')),
    sa.CheckConstraint("delivery_method <> 'pickup' OR delivery_fee = 0", name=op.f('ck_orders_pickup_is_free')),
    sa.CheckConstraint("delivery_method IN ('pickup', 'seller_delivery', 'platform_arranged')", name=op.f('ck_orders_delivery_method')),
    sa.CheckConstraint("order_type IN ('material', 'product')", name=op.f('ck_orders_order_type')),
    sa.CheckConstraint("status IN ('placed', 'fee_revised', 'confirmed', 'ready', 'out_for_delivery', 'completed', 'rejected', 'cancelled', 'expired', 'disputed', 'settled')", name=op.f('ck_orders_status')),
    sa.CheckConstraint('items_total >= 0 AND delivery_fee >= 0 AND total = items_total + delivery_fee', name=op.f('ck_orders_totals')),
    sa.ForeignKeyConstraint(['buyer_id'], ['users.id'], name=op.f('fk_orders_buyer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_orders_craftsman_id_craftsman_profiles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['group_id'], ['order_groups.id'], name=op.f('fk_orders_group_id_order_groups'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_orders_job_id_jobs'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['payer_id'], ['users.id'], name=op.f('fk_orders_payer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['seller_id'], ['seller_profiles.id'], name=op.f('fk_orders_seller_id_seller_profiles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['ship_to_address_id'], ['addresses.id'], name=op.f('fk_orders_ship_to_address_id_addresses'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_orders'))
    )
    op.create_index('ix_orders_buyer_status', 'orders', ['buyer_id', 'status'], unique=False)
    op.create_index(op.f('ix_orders_craftsman_id'), 'orders', ['craftsman_id'], unique=False)
    op.create_index(op.f('ix_orders_group_id'), 'orders', ['group_id'], unique=False)
    op.create_index(op.f('ix_orders_job_id'), 'orders', ['job_id'], unique=False)
    op.create_index(op.f('ix_orders_seller_id'), 'orders', ['seller_id'], unique=False)
    op.create_index('ix_orders_status_expires', 'orders', ['status', 'expires_at'], unique=False, postgresql_where=sa.text('expires_at IS NOT NULL'))
    op.create_table('disputes',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=True),
    sa.Column('job_id', sa.BigInteger(), nullable=True),
    sa.Column('raised_by', sa.BigInteger(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='open', nullable=False),
    sa.Column('outcome', sa.String(length=10), nullable=True),
    sa.Column('resolution_note', sa.Text(), nullable=True),
    sa.Column('restore_stock', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('resolved_by', sa.BigInteger(), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(status = 'resolved') = (outcome IS NOT NULL)", name=op.f('ck_disputes_resolved_has_outcome')),
    sa.CheckConstraint("outcome IS NULL OR outcome IN ('completed', 'cancelled', 'settled')", name=op.f('ck_disputes_outcome')),
    sa.CheckConstraint("status IN ('open', 'resolved')", name=op.f('ck_disputes_status')),
    sa.CheckConstraint('num_nonnulls(order_id, job_id) = 1', name=op.f('ck_disputes_exactly_one_subject')),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_disputes_job_id_jobs'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_disputes_order_id_orders'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['raised_by'], ['users.id'], name=op.f('fk_disputes_raised_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['resolved_by'], ['users.id'], name=op.f('fk_disputes_resolved_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_disputes'))
    )
    op.create_index(op.f('ix_disputes_job_id'), 'disputes', ['job_id'], unique=False)
    op.create_index(op.f('ix_disputes_order_id'), 'disputes', ['order_id'], unique=False)
    op.create_index('uq_disputes_open_job', 'disputes', ['job_id'], unique=True, postgresql_where=sa.text("status = 'open' AND job_id IS NOT NULL"))
    op.create_index('uq_disputes_open_order', 'disputes', ['order_id'], unique=True, postgresql_where=sa.text("status = 'open' AND order_id IS NOT NULL"))
    op.create_table('order_items',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_id', sa.BigInteger(), nullable=True),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('unit_price', sa.Integer(), nullable=False),
    sa.Column('line_total', sa.Integer(), nullable=False),
    sa.Column('length_mm', sa.Integer(), nullable=True),
    sa.Column('width_mm', sa.Integer(), nullable=True),
    sa.Column('thickness_mm', sa.Integer(), nullable=True),
    sa.Column('grade', sa.String(length=1), nullable=True),
    sa.CheckConstraint("grade IS NULL OR grade IN ('A', 'B', 'C')", name=op.f('ck_order_items_grade')),
    sa.CheckConstraint('num_nonnulls(listing_id, product_id) = 1', name=op.f('ck_order_items_exactly_one_item')),
    sa.CheckConstraint('quantity > 0 AND unit_price >= 0 AND line_total = quantity * unit_price', name=op.f('ck_order_items_amounts')),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_order_items_listing_id_listings'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_order_items_order_id_orders'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_order_items_product_id_products'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_order_items'))
    )
    op.create_index(op.f('ix_order_items_listing_id'), 'order_items', ['listing_id'], unique=False)
    op.create_index(op.f('ix_order_items_order_id'), 'order_items', ['order_id'], unique=False)
    op.create_index(op.f('ix_order_items_product_id'), 'order_items', ['product_id'], unique=False)
    op.create_table('order_status_history',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('from_status', sa.String(length=20), nullable=True),
    sa.Column('to_status', sa.String(length=20), nullable=False),
    sa.Column('actor_type', sa.String(length=20), nullable=False),
    sa.Column('actor_id', sa.BigInteger(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("actor_type IN ('buyer', 'provider', 'customer', 'craftsman', 'admin', 'system')", name=op.f('ck_order_status_history_actor_type')),
    sa.CheckConstraint("to_status IN ('placed', 'fee_revised', 'confirmed', 'ready', 'out_for_delivery', 'completed', 'rejected', 'cancelled', 'expired', 'disputed', 'settled')", name=op.f('ck_order_status_history_to_status')),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name=op.f('fk_order_status_history_actor_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_order_status_history_order_id_orders'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_order_status_history'))
    )
    op.create_index('ix_order_status_history_order', 'order_status_history', ['order_id', 'created_at'], unique=False)
    op.create_table('product_material_sources',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('listing_id', sa.BigInteger(), nullable=True),
    sa.Column('order_id', sa.BigInteger(), nullable=True),
    sa.Column('job_id', sa.BigInteger(), nullable=True),
    sa.Column('weight_kg', sa.Numeric(precision=8, scale=2), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.CheckConstraint('num_nonnulls(listing_id, order_id, job_id) >= 1', name=op.f('ck_product_material_sources_has_source')),
    sa.CheckConstraint('weight_kg IS NULL OR weight_kg > 0', name=op.f('ck_product_material_sources_weight_positive')),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_product_material_sources_job_id_jobs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['listing_id'], ['listings.id'], name=op.f('fk_product_material_sources_listing_id_listings'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_product_material_sources_order_id_orders'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_product_material_sources_product_id_products'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_product_material_sources'))
    )
    op.create_index(op.f('ix_product_material_sources_product_id'), 'product_material_sources', ['product_id'], unique=False)
    op.create_table('reviews',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('reviewer_id', sa.BigInteger(), nullable=False),
    sa.Column('craftsman_id', sa.BigInteger(), nullable=False),
    sa.Column('job_id', sa.BigInteger(), nullable=True),
    sa.Column('order_id', sa.BigInteger(), nullable=True),
    sa.Column('product_id', sa.BigInteger(), nullable=True),
    sa.Column('rating', sa.SmallInteger(), nullable=False),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('reply', sa.Text(), nullable=True),
    sa.Column('replied_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('is_removed', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('num_nonnulls(job_id, order_id) = 1', name=op.f('ck_reviews_exactly_one_subject')),
    sa.CheckConstraint('order_id IS NULL OR product_id IS NOT NULL', name=op.f('ck_reviews_order_review_has_product')),
    sa.CheckConstraint('rating BETWEEN 1 AND 5', name=op.f('ck_reviews_rating_range')),
    sa.ForeignKeyConstraint(['craftsman_id'], ['craftsman_profiles.id'], name=op.f('fk_reviews_craftsman_id_craftsman_profiles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], name=op.f('fk_reviews_job_id_jobs'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_reviews_order_id_orders'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_reviews_product_id_products'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reviewer_id'], ['users.id'], name=op.f('fk_reviews_reviewer_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reviews')),
    sa.UniqueConstraint('job_id', name=op.f('uq_reviews_job_id')),
    sa.UniqueConstraint('order_id', name=op.f('uq_reviews_order_id'))
    )
    op.create_index(op.f('ix_reviews_craftsman_id'), 'reviews', ['craftsman_id'], unique=False)
    op.create_index(op.f('ix_reviews_product_id'), 'reviews', ['product_id'], unique=False)
    op.create_index(op.f('ix_reviews_reviewer_id'), 'reviews', ['reviewer_id'], unique=False)
    op.create_table('transport_arrangements',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('order_id', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.String(length=20), server_default='pending', nullable=False),
    sa.Column('transporter_name', sa.String(length=120), nullable=True),
    sa.Column('transporter_phone', sa.String(length=20), nullable=True),
    sa.Column('final_fee', sa.Integer(), nullable=True),
    sa.Column('admin_id', sa.BigInteger(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('pending', 'arranged', 'in_transit', 'delivered', 'cancelled')", name=op.f('ck_transport_arrangements_status')),
    sa.CheckConstraint('final_fee IS NULL OR final_fee >= 0', name=op.f('ck_transport_arrangements_fee_non_negative')),
    sa.ForeignKeyConstraint(['admin_id'], ['users.id'], name=op.f('fk_transport_arrangements_admin_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], name=op.f('fk_transport_arrangements_order_id_orders'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_transport_arrangements')),
    sa.UniqueConstraint('order_id', name=op.f('uq_transport_arrangements_order_id'))
    )
    op.add_column('buyer_preferences', sa.Column('location', Geography(geometry_type='POINT', srid=4326, dimension=2, spatial_index=False, from_text='ST_GeogFromText', name='geography'), nullable=True))
    op.create_index('ix_buyer_preferences_location_gist', 'buyer_preferences', ['location'], unique=False, postgresql_using='gist')
    # ### end Alembic commands ###

    op.execute("""
        CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)
    for table in UPDATED_AT_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_updated_at BEFORE UPDATE ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )

    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM system_settings WHERE key = ANY(:keys)").bindparams(keys=[k for k, _, _ in SEED]))
    for table in UPDATED_AT_TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_updated_at ON {table}")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")
    op.drop_index('ix_buyer_preferences_location_gist', table_name='buyer_preferences', postgresql_using='gist')
    op.drop_column('buyer_preferences', 'location')
    op.drop_table('transport_arrangements')
    op.drop_index(op.f('ix_reviews_reviewer_id'), table_name='reviews')
    op.drop_index(op.f('ix_reviews_product_id'), table_name='reviews')
    op.drop_index(op.f('ix_reviews_craftsman_id'), table_name='reviews')
    op.drop_table('reviews')
    op.drop_index(op.f('ix_product_material_sources_product_id'), table_name='product_material_sources')
    op.drop_table('product_material_sources')
    op.drop_index('ix_order_status_history_order', table_name='order_status_history')
    op.drop_table('order_status_history')
    op.drop_index(op.f('ix_order_items_product_id'), table_name='order_items')
    op.drop_index(op.f('ix_order_items_order_id'), table_name='order_items')
    op.drop_index(op.f('ix_order_items_listing_id'), table_name='order_items')
    op.drop_table('order_items')
    op.drop_index('uq_disputes_open_order', table_name='disputes', postgresql_where=sa.text("status = 'open' AND order_id IS NOT NULL"))
    op.drop_index('uq_disputes_open_job', table_name='disputes', postgresql_where=sa.text("status = 'open' AND job_id IS NOT NULL"))
    op.drop_index(op.f('ix_disputes_order_id'), table_name='disputes')
    op.drop_index(op.f('ix_disputes_job_id'), table_name='disputes')
    op.drop_table('disputes')
    op.drop_index('ix_orders_status_expires', table_name='orders', postgresql_where=sa.text('expires_at IS NOT NULL'))
    op.drop_index(op.f('ix_orders_seller_id'), table_name='orders')
    op.drop_index(op.f('ix_orders_job_id'), table_name='orders')
    op.drop_index(op.f('ix_orders_group_id'), table_name='orders')
    op.drop_index(op.f('ix_orders_craftsman_id'), table_name='orders')
    op.drop_index('ix_orders_buyer_status', table_name='orders')
    op.drop_table('orders')
    op.drop_index('ix_job_status_history_job', table_name='job_status_history')
    op.drop_table('job_status_history')
    op.drop_table('job_settlements')
    op.drop_index(op.f('ix_job_payments_job_id'), table_name='job_payments')
    op.drop_table('job_payments')
    op.drop_index(op.f('ix_quote_lines_quote_id'), table_name='quote_lines')
    op.drop_table('quote_lines')
    op.drop_index('ix_jobs_status', table_name='jobs')
    op.drop_index(op.f('ix_jobs_customer_id'), table_name='jobs')
    op.drop_index(op.f('ix_jobs_craftsman_id'), table_name='jobs')
    op.drop_table('jobs')
    op.drop_index('uq_quotes_one_active', table_name='quotes', postgresql_where=sa.text("status = 'active'"))
    op.drop_table('quotes')
    op.drop_index('ix_request_invitations_status_expires', table_name='request_invitations')
    op.drop_index(op.f('ix_request_invitations_request_id'), table_name='request_invitations')
    op.drop_index(op.f('ix_request_invitations_craftsman_id'), table_name='request_invitations')
    op.drop_table('request_invitations')
    op.drop_index('uq_images_primary_request_id', table_name='images', postgresql_where=sa.text('is_primary AND request_id IS NOT NULL'))
    op.drop_index('uq_images_primary_product_id', table_name='images', postgresql_where=sa.text('is_primary AND product_id IS NOT NULL'))
    op.drop_index('uq_images_primary_portfolio_item_id', table_name='images', postgresql_where=sa.text('is_primary AND portfolio_item_id IS NOT NULL'))
    op.drop_index('uq_images_primary_listing_id', table_name='images', postgresql_where=sa.text('is_primary AND listing_id IS NOT NULL'))
    op.drop_index(op.f('ix_images_request_id'), table_name='images')
    op.drop_index(op.f('ix_images_product_id'), table_name='images')
    op.drop_index(op.f('ix_images_portfolio_item_id'), table_name='images')
    op.drop_index(op.f('ix_images_listing_id'), table_name='images')
    op.drop_table('images')
    op.drop_index(op.f('ix_template_extras_template_id'), table_name='template_extras')
    op.drop_table('template_extras')
    op.drop_index('ix_service_requests_delivery_location_gist', table_name='service_requests', postgresql_using='gist')
    op.drop_index('ix_service_requests_customer_status', table_name='service_requests')
    op.drop_table('service_requests')
    op.drop_index(op.f('ix_order_groups_buyer_id'), table_name='order_groups')
    op.drop_table('order_groups')
    op.drop_index(op.f('ix_listing_template_links_template_id'), table_name='listing_template_links')
    op.drop_table('listing_template_links')
    op.drop_index('ix_listing_events_listing_created', table_name='listing_events')
    op.drop_table('listing_events')
    op.drop_table('template_parts')
    op.drop_index(op.f('ix_service_offers_craftsman_id'), table_name='service_offers')
    op.drop_table('service_offers')
    op.drop_index('ix_products_search_vector', table_name='products', postgresql_using='gin')
    op.drop_index('ix_products_location_gist', table_name='products', postgresql_using='gist')
    op.drop_index(op.f('ix_products_craftsman_id'), table_name='products')
    op.drop_index('ix_products_active_category', table_name='products', postgresql_where=sa.text("status = 'active'"))
    op.drop_table('products')
    op.drop_index(op.f('ix_price_baseline_material_type_id'), table_name='price_baseline')
    op.drop_table('price_baseline')
    op.drop_index(op.f('ix_portfolio_items_craftsman_id'), table_name='portfolio_items')
    op.drop_table('portfolio_items')
    op.drop_index('ix_plan_runs_user_created', table_name='plan_runs')
    op.drop_index(op.f('ix_plan_runs_template_id'), table_name='plan_runs')
    op.drop_index('ix_plan_runs_destination_gist', table_name='plan_runs', postgresql_using='gist')
    op.drop_table('plan_runs')
    op.drop_index(op.f('ix_listings_seller_id'), table_name='listings')
    op.drop_index('ix_listings_search_vector', table_name='listings', postgresql_using='gin')
    op.drop_index(op.f('ix_listings_material_type_id'), table_name='listings')
    op.drop_index('ix_listings_location_gist', table_name='listings', postgresql_using='gist')
    op.drop_index('ix_listings_active_type_thickness', table_name='listings', postgresql_where=sa.text("status = 'active'"))
    op.drop_table('listings')
    op.drop_index(op.f('ix_craftsman_template_rates_template_id'), table_name='craftsman_template_rates')
    op.drop_table('craftsman_template_rates')
    op.drop_index(op.f('ix_craftsman_skills_category_id'), table_name='craftsman_skills')
    op.drop_table('craftsman_skills')
    op.drop_index(op.f('ix_templates_category_id'), table_name='templates')
    op.drop_table('templates')
    op.drop_index('ix_seller_profiles_status', table_name='seller_profiles')
    op.drop_index('ix_seller_profiles_location_gist', table_name='seller_profiles', postgresql_using='gist')
    op.drop_table('seller_profiles')
    op.drop_table('saved_items')
    op.drop_index('ix_reports_target', table_name='reports')
    op.drop_index('ix_reports_open', table_name='reports', postgresql_where=sa.text("status = 'open'"))
    op.drop_table('reports')
    op.drop_index('ix_notifications_user_unread', table_name='notifications', postgresql_where=sa.text('read_at IS NULL'))
    op.drop_index('ix_notifications_user_created', table_name='notifications')
    op.drop_table('notifications')
    op.drop_index('ix_messages_conversation_id', table_name='messages')
    op.drop_table('messages')
    op.drop_index(op.f('ix_material_types_category_id'), table_name='material_types')
    op.drop_table('material_types')
    op.drop_index('ix_craftsman_profiles_status', table_name='craftsman_profiles')
    op.drop_index('ix_craftsman_profiles_location_gist', table_name='craftsman_profiles', postgresql_using='gist')
    op.drop_table('craftsman_profiles')
    op.drop_index(op.f('ix_conversation_participants_user_id'), table_name='conversation_participants')
    op.drop_table('conversation_participants')
    op.drop_index('ix_admin_logs_entity', table_name='admin_logs')
    op.drop_index(op.f('ix_admin_logs_admin_id'), table_name='admin_logs')
    op.drop_table('admin_logs')
    op.drop_index('uq_addresses_one_default', table_name='addresses', postgresql_where=sa.text('is_default'))
    op.drop_index(op.f('ix_addresses_user_id'), table_name='addresses')
    op.drop_index('ix_addresses_location_gist', table_name='addresses', postgresql_using='gist')
    op.drop_table('addresses')
    op.drop_table('template_categories')
    op.drop_table('material_categories')
    op.drop_index('ix_conversations_context', table_name='conversations')
    op.drop_table('conversations')
    # ### end Alembic commands ###
