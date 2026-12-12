// MongoDB Docker entrypoint initialization for ReMatriX AI
const targetDb = db.getSiblingDB(process.env.MONGO_INITDB_DATABASE || "circuitrevive_ai");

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
  "price_references",
  "password_reset_tokens",
  "verification_tokens",
  "revoked_tokens",
];

collections.forEach((name) => {
  if (!targetDb.getCollectionNames().includes(name)) {
    targetDb.createCollection(name);
  }
});

targetDb.users.createIndex({ email: 1 }, { unique: true });
targetDb.customer_profiles.createIndex({ user_id: 1 }, { unique: true });
targetDb.uploaded_images.createIndex({ owner_id: 1, created_at: -1 });
targetDb.analyses.createIndex({ image_id: 1 }, { unique: true });
targetDb.analyses.createIndex({ owner_id: 1, created_at: -1 });
targetDb.detected_components.createIndex({ analysis_id: 1, created_at: -1 });
targetDb.condition_assessments.createIndex({ owner_id: 1, created_at: -1 });
targetDb.reusability_predictions.createIndex({ component_id: 1, created_at: -1 });
targetDb.recovery_estimations.createIndex({ owner_id: 1, created_at: -1 });
targetDb.ai_recommendations.createIndex({ owner_id: 1, created_at: -1 });
targetDb.recyclers.createIndex({ user_id: 1 }, { unique: true, sparse: true });
targetDb.recovery_history.createIndex({ owner_id: 1, created_at: -1 });
targetDb.notifications.createIndex({ user_id: 1, created_at: -1 });
targetDb.revoked_tokens.createIndex({ jti: 1 }, { unique: true });
targetDb.revoked_tokens.createIndex({ expires_at: 1 }, { expireAfterSeconds: 0 });
