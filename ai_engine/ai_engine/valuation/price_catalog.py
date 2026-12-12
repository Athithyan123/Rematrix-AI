"""Documented, dated demonstration price reference catalog for ReMatriX AI.

All bundled unit values are explicitly flagged with ``is_demonstration_data=True``
and carry documented reference dates and sources. They are provided solely for
academic demonstration and analytical estimation, never as guaranteed market prices.
"""

from dataclasses import asdict, dataclass
from typing import Any


DEMONSTRATION_PRICE_SOURCE = (
    "ReMatriX AI Demonstration Market & Commodity Reference Catalog v1.0 "
    "(Aggregated secondary electronics & e-waste material recovery benchmarks)"
)
DEMONSTRATION_REFERENCE_DATE = "2026-03-01"


@dataclass(frozen=True, slots=True)
class PriceReferenceEntry:
    component_category: str
    item_label: str
    reuse_reference_unit_usd: float
    repair_reference_unit_usd: float
    material_recovery_unit_usd: float
    typical_refurb_cost_usd: float
    currency: str = "USD"
    price_source: str = DEMONSTRATION_PRICE_SOURCE
    reference_date: str = DEMONSTRATION_REFERENCE_DATE
    is_demonstration_data: bool = True
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


DEFAULT_PRICE_REFERENCES: tuple[PriceReferenceEntry, ...] = (
    PriceReferenceEntry(
        component_category="RAM",
        item_label="DDR4 / DDR5 Memory Module (8GB-16GB Class)",
        reuse_reference_unit_usd=18.50,
        repair_reference_unit_usd=12.00,
        material_recovery_unit_usd=1.45,
        typical_refurb_cost_usd=2.50,
        notes="Demonstration unit benchmark for functional desktop/laptop DRAM DIMMs; gold-finger scrap yield drives material floor.",
    ),
    PriceReferenceEntry(
        component_category="CPU",
        item_label="Desktop / Workstation x86 Processor",
        reuse_reference_unit_usd=42.00,
        repair_reference_unit_usd=26.00,
        material_recovery_unit_usd=3.80,
        typical_refurb_cost_usd=5.00,
        notes="Demonstration benchmark assuming mid-tier multi-core consumer CPU; pin/pad straightening factored into refurbishment.",
    ),
    PriceReferenceEntry(
        component_category="Motherboard",
        item_label="Desktop / Embedded Main Logic Board",
        reuse_reference_unit_usd=36.00,
        repair_reference_unit_usd=24.00,
        material_recovery_unit_usd=5.20,
        typical_refurb_cost_usd=7.50,
        notes="Demonstration benchmark covering intact mainboard resale vs capacitor/BIOS repair vs high-grade PCB precious metal recovery.",
    ),
    PriceReferenceEntry(
        component_category="Capacitor",
        item_label="Electrolytic / Solid Polymer Capacitor",
        reuse_reference_unit_usd=0.65,
        repair_reference_unit_usd=0.40,
        material_recovery_unit_usd=0.08,
        typical_refurb_cost_usd=0.15,
        notes="Demonstration passive component benchmark; reused only after ESR/capacitance bench verification.",
    ),
    PriceReferenceEntry(
        component_category="Resistor",
        item_label="Precision / Power Resistor Package",
        reuse_reference_unit_usd=0.25,
        repair_reference_unit_usd=0.15,
        material_recovery_unit_usd=0.04,
        typical_refurb_cost_usd=0.05,
        notes="Demonstration passive component benchmark; primarily recovered in bulk assemblies or specialty power ratings.",
    ),
    PriceReferenceEntry(
        component_category="Circuit board",
        item_label="Multi-Layer Sub-Assembly / Daughterboard PCB",
        reuse_reference_unit_usd=16.00,
        repair_reference_unit_usd=11.00,
        material_recovery_unit_usd=2.90,
        typical_refurb_cost_usd=3.50,
        notes="Demonstration sub-board benchmark accounting for gold plating, copper trace weight, and IC recovery.",
    ),
    PriceReferenceEntry(
        component_category="Power supply component",
        item_label="Switching PSU Module / Regulator Stage",
        reuse_reference_unit_usd=19.00,
        repair_reference_unit_usd=13.50,
        material_recovery_unit_usd=2.40,
        typical_refurb_cost_usd=4.50,
        notes="Demonstration PSU assembly benchmark; transformer copper windings and aluminum heatsinks support material value.",
    ),
    PriceReferenceEntry(
        component_category="Storage device",
        item_label="SSD / HDD Storage Drive Unit",
        reuse_reference_unit_usd=24.00,
        repair_reference_unit_usd=15.00,
        material_recovery_unit_usd=2.10,
        typical_refurb_cost_usd=4.00,
        notes="Demonstration benchmark for consumer storage units; reuse assumes successful SMART diagnostics and secure wipe.",
    ),
    PriceReferenceEntry(
        component_category="Connector",
        item_label="Board-to-Board / I/O Interface Connector",
        reuse_reference_unit_usd=1.80,
        repair_reference_unit_usd=1.10,
        material_recovery_unit_usd=0.35,
        typical_refurb_cost_usd=0.30,
        notes="Demonstration benchmark for reusable sockets, headers, and gold-plated interface ports.",
    ),
    PriceReferenceEntry(
        component_category="Electronic cable",
        item_label="Insulated Copper Harness / Data Cable",
        reuse_reference_unit_usd=2.20,
        repair_reference_unit_usd=1.35,
        material_recovery_unit_usd=0.55,
        typical_refurb_cost_usd=0.35,
        notes="Demonstration benchmark for intact signal/power harnesses vs copper granulation recovery.",
    ),
)

_FALLBACK_ENTRY = PriceReferenceEntry(
    component_category="Circuit board",
    item_label="Unclassified Electronic Assembly (Fallback Demonstration Reference)",
    reuse_reference_unit_usd=8.00,
    repair_reference_unit_usd=5.00,
    material_recovery_unit_usd=1.20,
    typical_refurb_cost_usd=2.00,
    notes="Fallback demonstration pricing when a component category does not match a specific reference record.",
)

_CATEGORY_INDEX: dict[str, PriceReferenceEntry] = {
    entry.component_category.lower(): entry for entry in DEFAULT_PRICE_REFERENCES
}


def get_default_price_reference(component_category: str) -> dict[str, Any]:
    """Return the documented demonstration reference pricing dict for a category."""
    normalized = (component_category or "").strip().lower()
    entry = _CATEGORY_INDEX.get(normalized)
    if entry is None:
        # Partial match fallback for labels such as "PSU", "DRAM", etc.
        for key, candidate in _CATEGORY_INDEX.items():
            if key in normalized or normalized in key:
                entry = candidate
                break
    return (entry or _FALLBACK_ENTRY).to_dict()
