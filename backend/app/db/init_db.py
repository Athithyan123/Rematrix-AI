"""MongoDB index creation and demonstration catalog bootstrap."""

import logging
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from ai_engine.valuation.price_catalog import DEFAULT_PRICE_REFERENCES
from app.db import collections as cols
from app.db.mongodb import connect_to_mongo
from app.schemas.recycler import RECYCLER_COMPONENT_CATEGORIES, RECYCLER_EWASTE_CATEGORIES

logger = logging.getLogger(__name__)


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create unique, compound, and TTL indexes across all ReMatriX AI MongoDB collections."""
    index_cache: dict[str, list[dict]] = {}

    async def ensure(
        collection_name: str,
        keys: list[tuple[str, int]],
        *,
        name: str,
        unique: bool = False,
        sparse: bool = False,
        expire_after_seconds: int | None = None,
    ) -> None:
        if collection_name not in index_cache:
            cursor = await db[collection_name].list_indexes()
            index_cache[collection_name] = await cursor.to_list(length=None)

        wanted_keys = list(keys)
        existing = next(
            (
                index
                for index in index_cache[collection_name]
                if list(index.get("key", {}).items()) == wanted_keys
            ),
            None,
        )
        if existing:
            options_match = (
                bool(existing.get("unique", False)) == unique
                and bool(existing.get("sparse", False)) == sparse
                and existing.get("expireAfterSeconds") == expire_after_seconds
                and not existing.get("partialFilterExpression")
                and not existing.get("hidden", False)
            )
            if not options_match:
                raise RuntimeError(
                    f"Existing MongoDB index for {collection_name} has incompatible options."
                )
            return

        options: dict[str, object] = {"name": name}
        if unique:
            options["unique"] = True
        if sparse:
            options["sparse"] = True
        if expire_after_seconds is not None:
            options["expireAfterSeconds"] = expire_after_seconds
        await db[collection_name].create_index(keys, **options)
        index_cache[collection_name].append(
            {
                "key": dict(keys),
                "name": name,
                "unique": unique,
                "sparse": sparse,
                "expireAfterSeconds": expire_after_seconds,
            }
        )

    # Users and profiles
    await ensure(cols.USERS, [("email", ASCENDING)], unique=True, name="uq_users_email")
    await ensure(
        cols.USERS,
        [("role", ASCENDING), ("verification_status", ASCENDING)],
        name="idx_users_role_verif",
    )
    await ensure(cols.USERS, [("created_at", DESCENDING)], name="idx_users_created_at")
    await ensure(
        cols.CUSTOMER_PROFILES,
        [("user_id", ASCENDING)],
        unique=True,
        name="uq_customer_profiles_user_id",
    )
    await ensure(
        cols.CUSTOMER_PROFILES,
        [("email", ASCENDING)],
        unique=True,
        name="uq_customer_profiles_email",
    )

    # Uploads, analyses, and detected components
    await ensure(
        cols.UPLOADED_IMAGES,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_uploads_owner_created",
    )
    await ensure(cols.UPLOADED_IMAGES, [("board_type", ASCENDING)], name="idx_uploads_category")
    await ensure(cols.UPLOADED_IMAGES, [("status", ASCENDING)], name="idx_uploads_status")
    await ensure(cols.ANALYSES, [("image_id", ASCENDING)], unique=True, name="uq_analyses_image_id")
    await ensure(
        cols.ANALYSES,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_analyses_owner_created",
    )
    await ensure(cols.ANALYSES, [("status", ASCENDING)], name="idx_analyses_status")
    await ensure(
        cols.DETECTED_COMPONENTS,
        [("analysis_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_components_analysis",
    )
    await ensure(
        cols.DETECTED_COMPONENTS,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_components_owner",
    )
    await ensure(
        cols.DETECTED_COMPONENTS,
        [("category", ASCENDING)],
        name="idx_components_category",
    )

    # Condition and reusability assessments
    await ensure(
        cols.CONDITION_ASSESSMENTS,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_cond_assess_owner",
    )
    await ensure(
        cols.CONDITION_ASSESSMENTS,
        [("component_id", ASCENDING)],
        sparse=True,
        name="idx_cond_assess_component",
    )
    await ensure(
        cols.CONDITION_ASSESSMENTS,
        [("reusability_category", ASCENDING)],
        name="idx_cond_assess_reusability",
    )
    await ensure(
        cols.REUSABILITY_PREDICTIONS,
        [("component_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_reus_component",
    )
    await ensure(
        cols.REUSABILITY_PREDICTIONS,
        [("analysis_id", ASCENDING)],
        sparse=True,
        name="idx_reus_analysis",
    )
    await ensure(
        cols.REUSABILITY_PREDICTIONS,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_reus_owner",
    )

    # Recovery values, references, categories, and recommendations
    await ensure(
        cols.RECOVERY_ESTIMATIONS,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_valuation_owner",
    )
    await ensure(
        cols.RECOVERY_ESTIMATIONS,
        [("component_id", ASCENDING)],
        sparse=True,
        name="idx_valuation_component",
    )
    await ensure(
        cols.RECOVERY_ESTIMATIONS,
        [("analysis_id", ASCENDING)],
        sparse=True,
        name="idx_valuation_analysis",
    )
    await ensure(
        cols.PRICE_REFERENCES,
        [("component_category", ASCENDING)],
        name="idx_price_ref_category",
    )
    await ensure(
        cols.ADMIN_CATEGORIES,
        [("category_type", ASCENDING), ("name", ASCENDING)],
        unique=True,
        name="uq_admin_category_type_name",
    )
    await ensure(
        cols.AI_RECOMMENDATIONS,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_recs_owner",
    )
    await ensure(
        cols.AI_RECOMMENDATIONS,
        [("analysis_id", ASCENDING)],
        sparse=True,
        name="idx_recs_analysis",
    )
    await ensure(
        cols.AI_RECOMMENDATIONS,
        [("recommended_pathway", ASCENDING)],
        name="idx_recs_pathway",
    )

    # Recycler directory and delivery records
    await ensure(
        cols.RECYCLERS,
        [("user_id", ASCENDING)],
        unique=True,
        sparse=True,
        name="uq_recyclers_user_id",
    )
    await ensure(
        cols.RECYCLERS,
        [("verification_status", ASCENDING), ("created_at", DESCENDING)],
        name="idx_recyclers_verif",
    )
    await ensure(
        cols.RECYCLERS,
        [("accepted_categories", ASCENDING)],
        name="idx_recyclers_categories",
    )
    await ensure(
        cols.RECYCLERS,
        [("accepted_component_categories", ASCENDING)],
        name="idx_recyclers_comp_cats",
    )
    await ensure(
        cols.RECYCLERS,
        [("recycling_services", ASCENDING)],
        name="idx_recyclers_services",
    )
    await ensure(
        cols.RECYCLERS,
        [("service_location", ASCENDING)],
        name="idx_recyclers_location",
    )
    await ensure(
        cols.RECOVERY_HISTORY,
        [("owner_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_history_owner_created",
    )
    await ensure(
        cols.RECOVERY_HISTORY,
        [("analysis_id", ASCENDING)],
        sparse=True,
        name="idx_history_analysis",
    )
    await ensure(
        cols.COLLECTION_REQUESTS,
        [("customer_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_collections_customer",
    )
    await ensure(
        cols.COLLECTION_REQUESTS,
        [("assigned_agent_id", ASCENDING), ("status", ASCENDING)],
        name="idx_collections_agent_status",
    )
    await ensure(
        cols.DELIVERY_REQUESTS,
        [("customer_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_deliveries_customer",
    )
    await ensure(
        cols.DELIVERY_REQUESTS,
        [("recycler_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_deliveries_recycler",
    )
    await ensure(
        cols.DELIVERY_REQUESTS,
        [("status", ASCENDING), ("created_at", DESCENDING)],
        name="idx_deliveries_status",
    )
    await ensure(
        cols.DELIVERY_REQUESTS,
        [("analysis_id", ASCENDING)],
        sparse=True,
        name="idx_deliveries_analysis",
    )
    await ensure(
        cols.DELIVERY_REQUESTS,
        [("collection_request_id", ASCENDING)],
        sparse=True,
        name="idx_deliveries_collection",
    )
    await ensure(
        cols.NOTIFICATIONS,
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_notifications_user",
    )

    # Expiring authentication tokens
    await ensure(cols.REVOKED_TOKENS, [("jti", ASCENDING)], unique=True, name="uq_revoked_jti")
    await ensure(
        cols.REVOKED_TOKENS,
        [("expires_at", ASCENDING)],
        expire_after_seconds=0,
        name="ttl_revoked_tokens",
    )
    await ensure(
        cols.PASSWORD_RESET_TOKENS,
        [("token_hash", ASCENDING)],
        unique=True,
        name="uq_reset_token_hash",
    )
    await ensure(
        cols.PASSWORD_RESET_TOKENS,
        [("expires_at", ASCENDING)],
        expire_after_seconds=0,
        name="ttl_reset_tokens",
    )
    await ensure(
        cols.VERIFICATION_TOKENS,
        [("token_hash", ASCENDING)],
        unique=True,
        name="uq_verif_token_hash",
    )
    await ensure(
        cols.VERIFICATION_TOKENS,
        [("expires_at", ASCENDING)],
        expire_after_seconds=0,
        name="ttl_verif_tokens",
    )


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


async def seed_admin_categories(db: AsyncDatabase) -> int:
    """Seed managed category records from the existing supported category catalog."""
    catalog = [
        ("ewaste", name)
        for name in RECYCLER_EWASTE_CATEGORIES
    ] + [
        ("component", name)
        for name in RECYCLER_COMPONENT_CATEGORIES
    ]
    existing_rows = await db[cols.ADMIN_CATEGORIES].find(
        {}, {"category_type": 1, "name": 1}
    ).to_list(length=500)
    existing = {(row["category_type"], row["name"].casefold()) for row in existing_rows}
    now = cols.utc_now()
    missing = [
        {
            "category_type": category_type,
            "name": name,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
        for category_type, name in catalog
        if (category_type, name.casefold()) not in existing
    ]
    if missing:
        await db[cols.ADMIN_CATEGORIES].insert_many(missing, ordered=False)
    return await db[cols.ADMIN_CATEGORIES].count_documents({})


async def init_database(db: AsyncDatabase | None = None) -> None:
    """Initialize MongoDB collections, indexes, price references, and platform categories."""
    target_db = db if db is not None else await connect_to_mongo()
    try:
        await ensure_indexes(target_db)
        seeded = await seed_demonstration_price_references(target_db)
        category_count = await seed_admin_categories(target_db)
        logger.info(
            "MongoDB indexes ensured (%s); %d price references and %d managed categories available.",
            target_db.name,
            seeded,
            category_count,
        )
    except PyMongoError as exc:
        logger.warning("MongoDB initialization deferred due to connection error: %s", exc)
