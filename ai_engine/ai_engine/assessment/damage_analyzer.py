from dataclasses import dataclass, field
from typing import Any

DAMAGE_INDICATORS: tuple[str, ...] = (
    "burn_marks",
    "corrosion_oxidation",
    "bent_missing_pins",
    "cracked_casing",
    "swollen_capacitor",
    "solder_pad_damage",
    "pcb_delamination",
    "physical_contamination",
)

SEVERE_IRREVERSIBLE_INDICATORS = {
    "burn_marks",
    "cracked_casing",
    "swollen_capacitor",
    "pcb_delamination",
}

REPAIRABLE_INDICATORS = {
    "corrosion_oxidation",
    "bent_missing_pins",
    "solder_pad_damage",
    "physical_contamination",
}


@dataclass(slots=True)
class PhysicalInspectionInfo:
    pin_condition: str = "INTACT"           # INTACT | BENT | CORRODED | MISSING
    casing_condition: str = "INTACT"        # INTACT | SCRATCHED | CRACKED | BULGING
    thermal_discoloration: str = "NONE"     # NONE | MINOR | SEVERE
    solder_residue: str = "CLEAN"           # CLEAN | MODERATE | HEAVY
    notes: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "PhysicalInspectionInfo":
        d = data or {}
        return cls(
            pin_condition=str(d.get("pin_condition", "INTACT")).upper(),
            casing_condition=str(d.get("casing_condition", "INTACT")).upper(),
            thermal_discoloration=str(d.get("thermal_discoloration", "NONE")).upper(),
            solder_residue=str(d.get("solder_residue", "CLEAN")).upper(),
            notes=str(d.get("notes", "")).strip(),
        )


@dataclass(slots=True)
class FunctionalTestInfo:
    test_performed: bool = False
    test_status: str = "NOT_TESTED"         # NOT_TESTED | PASSED | MARGINAL | FAILED
    continuity_ok: bool | None = None
    esr_within_spec: bool | None = None
    voltage_regulation_ok: bool | None = None
    measured_notes: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "FunctionalTestInfo":
        d = data or {}
        performed = bool(d.get("test_performed", False))
        raw_status = str(d.get("test_status", "NOT_TESTED")).upper()
        if not performed:
            raw_status = "NOT_TESTED"
        return cls(
            test_performed=performed,
            test_status=raw_status,
            continuity_ok=d.get("continuity_ok"),
            esr_within_spec=d.get("esr_within_spec"),
            voltage_regulation_ok=d.get("voltage_regulation_ok"),
            measured_notes=str(d.get("measured_notes", "")).strip(),
        )


@dataclass(slots=True)
class DamageAnalysisResult:
    visual_condition: str
    visual_integrity_score: float
    electrical_status: str
    severe_damage_flags: list[str] = field(default_factory=list)
    repairable_damage_flags: list[str] = field(default_factory=list)


class DamageIndicatorAnalyzer:
    """Separates external visual/physical inspection findings from functional electrical test status."""

    @staticmethod
    def analyze(
        *,
        image_features: dict[str, Any],
        damage_indicators: list[str],
        physical: PhysicalInspectionInfo,
        functional: FunctionalTestInfo,
    ) -> DamageAnalysisResult:
        normalized_indicators = [ind.strip().lower() for ind in damage_indicators if ind.strip()]
        severe_flags = [ind for ind in normalized_indicators if ind in SEVERE_IRREVERSIBLE_INDICATORS]
        repairable_flags = [ind for ind in normalized_indicators if ind in REPAIRABLE_INDICATORS]

        if physical.casing_condition in {"CRACKED", "BULGING"} and "cracked_casing" not in severe_flags:
            severe_flags.append(f"casing:{physical.casing_condition.lower()}")
        if physical.thermal_discoloration == "SEVERE" and "burn_marks" not in severe_flags:
            severe_flags.append("thermal_discoloration:severe")

        if physical.pin_condition in {"BENT", "CORRODED"}:
            repairable_flags.append(f"pins:{physical.pin_condition.lower()}")
        if physical.pin_condition == "MISSING":
            severe_flags.append("pins:missing")
        if physical.solder_residue == "HEAVY":
            repairable_flags.append("solder_residue:heavy")

        # Visual integrity score derived transparently from indicators + physical state + image ratios
        penalty = (
            len(severe_flags) * 32.0
            + len(repairable_flags) * 14.0
            + (12.0 if physical.thermal_discoloration == "MINOR" else 0.0)
            + (8.0 if physical.casing_condition == "SCRATCHED" else 0.0)
            + float(image_features.get("dark_burn_pixel_ratio", 0.0)) * 20.0
            + float(image_features.get("oxidation_tint_ratio", 0.0)) * 18.0
        )
        visual_score = round(max(0.0, min(100.0, 100.0 - penalty)), 2)

        if severe_flags:
            visual_condition = "Severe Physical / Thermal Damage"
        elif repairable_flags or physical.thermal_discoloration == "MINOR":
            visual_condition = "Repairable Physical Wear"
        elif physical.casing_condition == "SCRATCHED" or physical.solder_residue == "MODERATE":
            visual_condition = "Minor Surface Wear"
        else:
            visual_condition = "Visually Intact"

        if not functional.test_performed:
            electrical_status = "NOT_VERIFIED_PHOTO_ONLY"
        else:
            electrical_status = f"TEST_{functional.test_status}"

        return DamageAnalysisResult(
            visual_condition=visual_condition,
            visual_integrity_score=visual_score,
            electrical_status=electrical_status,
            severe_damage_flags=severe_flags,
            repairable_damage_flags=repairable_flags,
        )
