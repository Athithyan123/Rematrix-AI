from typing import Any


EXTRACTION_TIME_MINUTES: dict[str, float] = {
    "RAM": 0.8,
    "CPU": 1.5,
    "Motherboard": 4.0,
    "Capacitor": 1.2,
    "Resistor": 0.5,
    "Circuit board": 3.0,
    "Power supply component": 2.2,
    "Storage device": 1.8,
    "Connector": 2.0,
    "Electronic cable": 0.6,
}

EXTRACTION_METHOD: dict[str, str] = {
    "RAM": "DIMM Latch Release & Contact Inspection",
    "CPU": "Zero-Insertion-Force Socket Release / Thermal Paste Clean",
    "Motherboard": "Chassis Screw Unmount & ESD Tray Separation",
    "Capacitor": "Vacuum Desoldering Gun (290 C)",
    "Resistor": "Dual-Tip Tweezers Iron",
    "Circuit board": "Modular Hot-Air Rework & Fixture Removal",
    "Power supply component": "High-Wattage Desoldering & Capacitor Discharge Check",
    "Storage device": "SATA/NVMe Bay Unmount & SMART Health Check",
    "Connector": "Solder Pot / Vacuum Desoldering",
    "Electronic cable": "Harness Clip Release & Continuity Check",
}


class RecoveryOptimizer:
    """Orders component extraction to maximize recovered value per unit desoldering effort."""

    def optimize(
        self,
        components: list[dict[str, Any]],
        strategy: str = "MAX_VALUE_PER_MINUTE",
        max_minutes: float | None = None,
        min_reusability_score: float = 40.0,
    ) -> dict[str, Any]:
        eligible = [
            c for c in components if float(c.get("reusability_score", 0.0)) >= min_reusability_score
        ]

        scored_items: list[dict[str, Any]] = []
        for item in eligible:
            category = item.get("category", "Circuit board")
            est_minutes = EXTRACTION_TIME_MINUTES.get(category, 2.0)
            est_value = float(item.get("estimated_value_usd", 0.0))
            efficiency_ratio = est_value / max(est_minutes, 0.25)

            scored_items.append(
                {
                    "component_id": item.get("component_id"),
                    "component": item.get("label", category),
                    "category": category,
                    "disposition": item.get("disposition", "REFURBISH"),
                    "reusability_score": float(item.get("reusability_score", 0.0)),
                    "method": EXTRACTION_METHOD.get(category, "Controlled Hot-Air Rework"),
                    "estimated_minutes": est_minutes,
                    "net_value_usd": round(est_value, 2),
                    "value_per_minute": round(efficiency_ratio, 2),
                    "safety_note": (
                        "Verify discharge on high-voltage capacitors before handling."
                        if "Power supply" in category or "Capacitor" in category
                        else "Use ESD-safe grounding strap and inspect pins/contacts."
                    ),
                }
            )

        if strategy == "HIGHEST_VALUE_FIRST":
            scored_items.sort(key=lambda x: x["net_value_usd"], reverse=True)
        else:
            scored_items.sort(key=lambda x: x["value_per_minute"], reverse=True)

        selected_sequence: list[dict[str, Any]] = []
        accumulated_minutes = 0.0
        accumulated_value = 0.0

        for step in scored_items:
            if max_minutes is not None and (accumulated_minutes + step["estimated_minutes"]) > max_minutes:
                continue
            step_copy = dict(step)
            step_copy["priority"] = len(selected_sequence) + 1
            selected_sequence.append(step_copy)
            accumulated_minutes += step["estimated_minutes"]
            accumulated_value += step["net_value_usd"]

        return {
            "strategy": strategy,
            "total_estimated_value_usd": round(accumulated_value, 2),
            "total_estimated_minutes": round(accumulated_minutes, 2),
            "sequence": selected_sequence,
        }
