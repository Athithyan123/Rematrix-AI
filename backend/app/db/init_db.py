"""MongoDB index creation and demonstration catalog bootstrap."""

import logging
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from ai_engine.valuation.price_catalog import DEFAULT_PRICE_REFERENCES
from app.db import collections as cols
from app.db.mongodb import connect_to_mongo

logger = logging.getLogger(__name__)


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create unique, compound, and TTL indexes across all ReMatriX AI MongoDB collections."""
    # 1. users
    await db[cols.USERS].create_index([("email", ASCENDING)], unique=True, name="uq_users_email")
    await db[cols.USERS].create_index([("role", ASCENDING), ("verification_status", ASCENDING)], name="idx_users_role_verif")
    await db[cols.USERS].create_index([("created_at", DESCENDING)], name="idx_users_created_at")

    # 2. customer_profiles
    await db[cols.CUSTOMER_PROFILES].create_index([("user_id", ASCENDING)], unique=True, name="uq_customer_profiles_user_id")
    await db[cols.CUSTOMER_PROFILES].create_index([("email", ASCENDING)], unique=True, name="uq_customer_profiles_email")

    # 3. uploaded_images
    await db[cols.UPLOADED_IMAGES].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_uploads_owner_created")
    await db[cols.UPLOADED_IMAGES].create_index([("board_type", ASCENDING)], name="idx_uploads_category")
    await db[cols.UPLOADED_IMAGES].create_index([("status", ASCENDING)], name="idx_uploads_status")

    # 4. analyses
    await db[cols.ANALYSES].create_index([("image_id", ASCENDING)], unique=True, name="uq_analyses_image_id")
    await db[cols.ANALYSES].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_analyses_owner_created")
    await db[cols.ANALYSES].create_index([("status", ASCENDING)], name="idx_analyses_status")

    # 5. detected_components
    await db[cols.DETECTED_COMPONENTS].create_index([("analysis_id", ASCENDING), ("created_at", DESCENDING)], name="idx_components_analysis")
    await db[cols.DETECTED_COMPONENTS].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_components_owner")
    await db[cols.DETECTED_COMPONENTS].create_index([("category", ASCENDING)], name="idx_components_category")

    # 6. condition_assessments
    await db[cols.CONDITION_ASSESSMENTS].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_cond_assess_owner")
    await db[cols.CONDITION_ASSESSMENTS].create_index([("component_id", ASCENDING)], sparse=True, name="idx_cond_assess_component")
    await db[cols.CONDITION_ASSESSMENTS].create_index([("reusability_category", ASCENDING)], name="idx_cond_assess_reusability")

    # 7. reusability_predictions
    await db[cols.REUSABILITY_PREDICTIONS].create_index([("component_id", ASCENDING), ("created_at", DESCENDING)], name="idx_reus_component")
    await db[cols.REUSABILITY_PREDICTIONS].create_index([("analysis_id", ASCENDING)], sparse=True, name="idx_reus_analysis")
    await db[cols.REUSABILITY_PREDICTIONS].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_reus_owner")

    # 8. recovery_estimations + price_references
    await db[cols.RECOVERY_ESTIMATIONS].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_valuation_owner")
    await db[cols.RECOVERY_ESTIMATIONS].create_index([("component_id", ASCENDING)], sparse=True, name="idx_valuation_component")
    await db[cols.RECOVERY_ESTIMATIONS].create_index([("analysis_id", ASCENDING)], sparse=True, name="idx_valuation_analysis")
    await db[cols.PRICE_REFERENCES].create_index([("component_category", ASCENDING)], name="idx_price_ref_category")

    # 9. ai_recommendations
    await db[cols.AI_RECOMMENDATIONS].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_recs_owner")
    await db[cols.AI_RECOMMENDATIONS].create_index([("analysis_id", ASCENDING)], sparse=True, name="idx_recs_analysis")
    await db[cols.AI_RECOMMENDATIONS].create_index([("recommended_pathway", ASCENDING)], name="idx_recs_pathway")

    # 10. recyclers
    await db[cols.RECYCLERS].create_index([("user_id", ASCENDING)], unique=True, sparse=True, name="uq_recyclers_user_id")
    await db[cols.RECYCLERS].create_index([("verification_status", ASCENDING), ("created_at", DESCENDING)], name="idx_recyclers_verif")
    await db[cols.RECYCLERS].create_index([("accepted_categories", ASCENDING)], name="idx_recyclers_categories")
    await db[cols.RECYCLERS].create_index([("accepted_component_categories", ASCENDING)], name="idx_recyclers_comp_cats")
    await db[cols.RECYCLERS].create_index([("recycling_services", ASCENDING)], name="idx_recyclers_services")
    await db[cols.RECYCLERS].create_index([("service_location", ASCENDING)], name="idx_recyclers_location")

    # 11. recovery_history + collection_requests + delivery_requests
    await db[cols.RECOVERY_HISTORY].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_history_owner_created")
    await db[cols.RECOVERY_HISTORY].create_index([("analysis_id", ASCENDING)], sparse=True, name="idx_history_analysis")
    await db[cols.COLLECTION_REQUESTS].create_index([("customer_id", ASCENDING), ("created_at", DESCENDING)], name="idx_collections_customer")
    await db[cols.DELIVERY_REQUESTS].create_index([("customer_id", ASCENDING), ("created_at", DESCENDING)], name="idx_deliveries_customer")
    await db[cols.DELIVERY_REQUESTS].create_index([("recycler_id", ASCENDING), ("created_at", DESCENDING)], name="idx_deliveries_recycler")
    await db[cols.DELIVERY_REQUESTS].create_index([("status", ASCENDING), ("created_at", DESCENDING)], name="idx_deliveries_status")
    await db[cols.DELIVERY_REQUESTS].create_index([("analysis_id", ASCENDING)], sparse=True, name="idx_deliveries_analysis")
    await db[cols.DELIVERY_REQUESTS].create_index([("collection_request_id", ASCENDING)], sparse=True, name="idx_deliveries_collection")

    # 12. notifications
    await db[cols.NOTIFICATIONS].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_notifications_user")

    # Auth tokens (with unique/TTL indexes)
    await db[cols.REVOKED_TOKENS].create_index([("jti", ASCENDING)], unique=True, name="uq_revoked_jti")
    await db[cols.REVOKED_TOKENS].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_revoked_tokens")
    await db[cols.PASSWORD_RESET_TOKENS].create_index([("token_hash", ASCENDING)], unique=True, name="uq_reset_token_hash")
    await db[cols.VERIFICATION_TOKENS].create_index([("token_hash", ASCENDING)], unique=True, name="uq_verif_token_hash")


async def seed_demonstration_price_references(db: AsyncDatabase) -> int:
    """Seed documented, dated demonstration pricing into MongoDB if catalog is empty."""
    existing = await db[cols.PRICE_REFERENCES].count_documents({})
    if existing > 0:
        return existing

    now = cols.utc_now()
    docs = [
        {
            "component_category": entry.component_category,
            "item_label": entry.item_label,
            "reuse_reference_unit_usd": entry.reuse_reference_unit_usd,
            "repair_reference_unit_usd": entry.repair_reference_unit_usd,
            "material_recovery_unit_usd": entry.material_recovery_unit_usd,
            "typical_refurb_cost_usd": entry.typical_refurb_cost_usd,
            "currency": entry.currency,
            "price_source": entry.price_source,
            "reference_date": entry.reference_date,
            "is_demonstration_data": entry.is_demonstration_data,
            "notes": entry.notes,
            "created_at": now,
        }
        for entry in DEFAULT_PRICE_REFERENCES
    ]
    await db[cols.PRICE_REFERENCES].insert_many(docs)
    return len(docs)


async def init_database(db: AsyncDatabase | None = None) -> None:
    """Initialize MongoDB collections, indexes, and demonstration price catalog."""
    target_db = db if db is not None else await connect_to_mongo()
    try:
        await ensure_indexes(target_db)
        seeded = await seed_demonstration_price_references(target_db)
        logger.info("MongoDB indexes ensured (%s); %d price references available.", target_db.name, seeded)
    except PyMongoError as exc:
        logger.warning("MongoDB initialization deferred due to connection error: %s", exc)
