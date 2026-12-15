// MongoDB initialization for ReMatriX AI.
const appEnv = String(process.env.APP_ENV || "development").toLowerCase();
const isProduction = appEnv === "production" || appEnv === "prod";
const isDevelopment = appEnv === "development" || appEnv === "dev";
const defaultDatabase = isProduction
  ? "rematrix_ai"
  : appEnv === "test"
    ? "rematrix_ai_test"
    : "rematrix_ai_dev";
const databaseName = process.env.MONGO_INITDB_DATABASE || defaultDatabase;

if (!isProduction && !isDevelopment && appEnv !== "test") {
  throw new Error("APP_ENV must be development, test, or production.");
}
if (isProduction && databaseName !== "rematrix_ai") {
  throw new Error("Production initialization must target rematrix_ai.");
}
if (!isProduction && databaseName === "rematrix_ai") {
  throw new Error("Non-production initialization cannot target rematrix_ai.");
}
if (appEnv === "test" && databaseName !== "rematrix_ai_test") {
  throw new Error("Test initialization must target rematrix_ai_test.");
}
if (appEnv !== "test" && databaseName === "rematrix_ai_test") {
  throw new Error("Only test initialization may target rematrix_ai_test.");
}
if (isDevelopment && databaseName !== "rematrix_ai_dev") {
  throw new Error("Development initialization must target rematrix_ai_dev.");
}

const targetDb = db.getSiblingDB(databaseName);
const collections = [
  "users",
  "customer_profiles",
  "uploaded_images",
  "analyses",
  "detected_components",
  "condition_assessments",
  "reusability_predictions",
  "recovery_estimations",
  "ai_recommendations",
  "recyclers",
  "recovery_history",
  "notifications",
  "collection_requests",
  "delivery_requests",
  "price_references",
  "admin_categories",
  "password_reset_tokens",
  "verification_tokens",
  "revoked_tokens",
];

collections.forEach((name) => {
  if (!targetDb.getCollectionNames().includes(name)) {
    targetDb.createCollection(name);
  }
});

function ensureIndex(collectionName, keys, options = {}) {
  const collection = targetDb.getCollection(collectionName);
  const expectedKeys = Object.entries(keys);
  const existing = collection.getIndexes().find((index) =>
    JSON.stringify(Object.entries(index.key)) === JSON.stringify(expectedKeys)
  );
  const expireAfterSeconds = options.expireAfterSeconds;

  if (existing) {
    const optionsMatch =
      Boolean(existing.unique) === Boolean(options.unique) &&
      Boolean(existing.sparse) === Boolean(options.sparse) &&
      existing.expireAfterSeconds === expireAfterSeconds &&
      !existing.partialFilterExpression &&
      !existing.hidden;
    if (!optionsMatch) {
      throw new Error(`Existing index for ${collectionName} has incompatible options.`);
    }
    return;
  }

  collection.createIndex(keys, options);
}

ensureIndex("users", { email: 1 }, { name: "uq_users_email", unique: true });
ensureIndex(
  "users",
  { role: 1, verification_status: 1 },
  { name: "idx_users_role_verif" }
);
ensureIndex("users", { created_at: -1 }, { name: "idx_users_created_at" });
ensureIndex("customer_profiles", { user_id: 1 }, {
  name: "uq_customer_profiles_user_id",
  unique: true,
});
ensureIndex("customer_profiles", { email: 1 }, {
  name: "uq_customer_profiles_email",
  unique: true,
});

ensureIndex("uploaded_images", { owner_id: 1, created_at: -1 }, {
  name: "idx_uploads_owner_created",
});
ensureIndex("uploaded_images", { board_type: 1 }, { name: "idx_uploads_category" });
ensureIndex("uploaded_images", { status: 1 }, { name: "idx_uploads_status" });
ensureIndex("analyses", { image_id: 1 }, { name: "uq_analyses_image_id", unique: true });
ensureIndex("analyses", { owner_id: 1, created_at: -1 }, {
  name: "idx_analyses_owner_created",
});
ensureIndex("analyses", { status: 1 }, { name: "idx_analyses_status" });
ensureIndex("detected_components", { analysis_id: 1, created_at: -1 }, {
  name: "idx_components_analysis",
});
ensureIndex("detected_components", { owner_id: 1, created_at: -1 }, {
  name: "idx_components_owner",
});
ensureIndex("detected_components", { category: 1 }, { name: "idx_components_category" });

ensureIndex("condition_assessments", { owner_id: 1, created_at: -1 }, {
  name: "idx_cond_assess_owner",
});
ensureIndex("condition_assessments", { component_id: 1 }, {
  name: "idx_cond_assess_component",
  sparse: true,
});
ensureIndex("condition_assessments", { reusability_category: 1 }, {
  name: "idx_cond_assess_reusability",
});
ensureIndex("reusability_predictions", { component_id: 1, created_at: -1 }, {
  name: "idx_reus_component",
});
ensureIndex("reusability_predictions", { analysis_id: 1 }, {
  name: "idx_reus_analysis",
  sparse: true,
});
ensureIndex("reusability_predictions", { owner_id: 1, created_at: -1 }, {
  name: "idx_reus_owner",
});

ensureIndex("recovery_estimations", { owner_id: 1, created_at: -1 }, {
  name: "idx_valuation_owner",
});
ensureIndex("recovery_estimations", { component_id: 1 }, {
  name: "idx_valuation_component",
  sparse: true,
});
ensureIndex("recovery_estimations", { analysis_id: 1 }, {
  name: "idx_valuation_analysis",
  sparse: true,
});
ensureIndex("price_references", { component_category: 1 }, {
  name: "idx_price_ref_category",
});
ensureIndex("admin_categories", { category_type: 1, name: 1 }, {
  name: "uq_admin_category_type_name",
  unique: true,
});
ensureIndex("ai_recommendations", { owner_id: 1, created_at: -1 }, {
  name: "idx_recs_owner",
});
ensureIndex("ai_recommendations", { analysis_id: 1 }, {
  name: "idx_recs_analysis",
  sparse: true,
});
ensureIndex("ai_recommendations", { recommended_pathway: 1 }, {
  name: "idx_recs_pathway",
});

ensureIndex("recyclers", { user_id: 1 }, {
  name: "uq_recyclers_user_id",
  unique: true,
  sparse: true,
});
ensureIndex("recyclers", { verification_status: 1, created_at: -1 }, {
  name: "idx_recyclers_verif",
});
ensureIndex("recyclers", { accepted_categories: 1 }, {
  name: "idx_recyclers_categories",
});
ensureIndex("recyclers", { accepted_component_categories: 1 }, {
  name: "idx_recyclers_comp_cats",
});
ensureIndex("recyclers", { recycling_services: 1 }, {
  name: "idx_recyclers_services",
});
ensureIndex("recyclers", { service_location: 1 }, {
  name: "idx_recyclers_location",
});

ensureIndex("recovery_history", { owner_id: 1, created_at: -1 }, {
  name: "idx_history_owner_created",
});
ensureIndex("recovery_history", { analysis_id: 1 }, {
  name: "idx_history_analysis",
  sparse: true,
});
ensureIndex("collection_requests", { customer_id: 1, created_at: -1 }, {
  name: "idx_collections_customer",
});
ensureIndex("collection_requests", { assigned_agent_id: 1, status: 1 }, {
  name: "idx_collections_agent_status",
});
ensureIndex("delivery_requests", { customer_id: 1, created_at: -1 }, {
  name: "idx_deliveries_customer",
});
ensureIndex("delivery_requests", { recycler_id: 1, created_at: -1 }, {
  name: "idx_deliveries_recycler",
});
ensureIndex("delivery_requests", { status: 1, created_at: -1 }, {
  name: "idx_deliveries_status",
});
ensureIndex("delivery_requests", { analysis_id: 1 }, {
  name: "idx_deliveries_analysis",
  sparse: true,
});
ensureIndex("delivery_requests", { collection_request_id: 1 }, {
  name: "idx_deliveries_collection",
  sparse: true,
});
ensureIndex("notifications", { user_id: 1, created_at: -1 }, {
  name: "idx_notifications_user",
});

ensureIndex("revoked_tokens", { jti: 1 }, { name: "uq_revoked_jti", unique: true });
ensureIndex("revoked_tokens", { expires_at: 1 }, {
  name: "ttl_revoked_tokens",
  expireAfterSeconds: 0,
});
ensureIndex("password_reset_tokens", { token_hash: 1 }, {
  name: "uq_reset_token_hash",
  unique: true,
});
ensureIndex("password_reset_tokens", { expires_at: 1 }, {
  name: "ttl_reset_tokens",
  expireAfterSeconds: 0,
});
ensureIndex("verification_tokens", { token_hash: 1 }, {
  name: "uq_verif_token_hash",
  unique: true,
});
ensureIndex("verification_tokens", { expires_at: 1 }, {
  name: "ttl_verif_tokens",
  expireAfterSeconds: 0,
});
