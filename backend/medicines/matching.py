"""
MediSwitch Module A - Strict Medicine Substitute Matching & Price Comparison Engine
Single Source of Truth: docs/Projec.docx (Section 5.1)
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from core.models import Medicine, MedicinePrice

CONSULTATION_NOTICE = (
    "Results shown below are POTENTIAL MATCHES based on recorded active ingredients, "
    "strength, dosage form, route, and release type. Always consult a qualified doctor "
    "or licensed pharmacist before substituting any prescribed medicine."
)


def _norm_text(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def _format_strength(val: Decimal) -> str:
    normalized = val.normalize()
    text = format(normalized, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def build_ingredient_signature(medicine: Medicine) -> Tuple[Tuple[int, Decimal, str], ...]:
    items = []
    for link in medicine.medicine_ingredients.all():
        items.append(
            (
                link.ingredient_id,
                Decimal(link.strength).normalize(),
                _norm_text(link.unit),
            )
        )
    items.sort(key=lambda x: x[0])
    return tuple(items)


def serialize_ingredients(medicine: Medicine) -> List[Dict]:
    links = sorted(
        medicine.medicine_ingredients.all(),
        key=lambda l: l.ingredient.ingredient_name.lower(),
    )
    return [
        {
            "ingredient_id": link.ingredient_id,
            "ingredient_name": link.ingredient.ingredient_name,
            "strength": _format_strength(Decimal(link.strength)),
            "unit": link.unit,
            "display": f"{link.ingredient.ingredient_name} {_format_strength(Decimal(link.strength))} {link.unit}",
        }
        for link in links
    ]


def serialize_latest_price(medicine: Medicine) -> Optional[Dict]:
    prices = list(medicine.prices.all())
    if not prices:
        return None
    prices.sort(key=lambda p: (p.updated_at, p.price_id), reverse=True)
    latest: MedicinePrice = prices[0]

    per_unit_price = None
    per_unit_note = None
    if latest.unit_count is not None and latest.unit_count > 0 and latest.pack_unit:
        raw_unit = Decimal(latest.price) / Decimal(latest.unit_count)
        per_unit_price = float(raw_unit.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    else:
        per_unit_note = "Per-unit cost omitted: reliable unit count/unit not available for this pack."

    return {
        "price_id": latest.price_id,
        "pack_size": latest.pack_size,
        "unit_count": float(latest.unit_count) if latest.unit_count is not None else None,
        "pack_unit": latest.pack_unit,
        "price": float(latest.price),
        "per_unit_price": per_unit_price,
        "per_unit_note": per_unit_note,
        "source": latest.source,
        "updated_at": latest.updated_at.isoformat(),
    }


def serialize_medicine_summary(medicine: Medicine) -> Dict:
    return {
        "medicine_id": medicine.medicine_id,
        "brand_name": medicine.brand_name,
        "generic_name": medicine.generic_name,
        "manufacturer": medicine.manufacturer,
        "dosage_form": medicine.dosage_form,
        "route": medicine.route,
        "release_type": medicine.release_type,
        "requires_prescription": bool(medicine.requires_prescription),
        "common_uses": medicine.common_uses,
        "info_source": medicine.info_source,
        "ingredients": serialize_ingredients(medicine),
        "latest_price": serialize_latest_price(medicine),
    }


def explain_mismatch(target: Medicine, candidate: Medicine) -> List[str]:
    reasons: List[str] = []

    if _norm_text(target.dosage_form) != _norm_text(candidate.dosage_form):
        reasons.append(f"Dosage form mismatch ({candidate.dosage_form} vs {target.dosage_form})")
    if _norm_text(target.route) != _norm_text(candidate.route):
        reasons.append(f"Route mismatch ({candidate.route} vs {target.route})")
    if _norm_text(target.release_type) != _norm_text(candidate.release_type):
        reasons.append(f"Release type mismatch ({candidate.release_type} vs {target.release_type})")

    target_map = {
        link.ingredient_id: (link.ingredient.ingredient_name, Decimal(link.strength), link.unit)
        for link in target.medicine_ingredients.all()
    }
    cand_map = {
        link.ingredient_id: (link.ingredient.ingredient_name, Decimal(link.strength), link.unit)
        for link in candidate.medicine_ingredients.all()
    }

    target_ids = set(target_map.keys())
    cand_ids = set(cand_map.keys())

    if target_ids != cand_ids:
        missing = [target_map[i][0] for i in sorted(target_ids - cand_ids)]
        extra = [cand_map[i][0] for i in sorted(cand_ids - target_ids)]
        parts = []
        if missing:
            parts.append(f"missing {', '.join(missing)}")
        if extra:
            parts.append(f"contains extra {', '.join(extra)}")
        reasons.append(f"Active ingredient combination mismatch ({'; '.join(parts)})")
    else:
        for ing_id in sorted(target_ids):
            t_name, t_str, t_unit = target_map[ing_id]
            _, c_str, c_unit = cand_map[ing_id]
            if t_str.normalize() != c_str.normalize() or _norm_text(t_unit) != _norm_text(c_unit):
                reasons.append(
                    f"Strength mismatch for {t_name} ({_format_strength(c_str)} {c_unit} vs {_format_strength(t_str)} {t_unit})"
                )

    return reasons


def compute_strict_substitutes(target: Medicine, all_medicines: List[Medicine]) -> Dict:
    target_sig = build_ingredient_signature(target)
    target_ing_ids = {item[0] for item in target_sig}
    target_summary = serialize_medicine_summary(target)
    target_price = target_summary["latest_price"]

    potential_matches: List[Dict] = []
    excluded_near_matches: List[Dict] = []

    for cand in all_medicines:
        if cand.medicine_id == target.medicine_id:
            continue

        cand_sig = build_ingredient_signature(cand)
        cand_ing_ids = {item[0] for item in cand_sig}

        same_attrs = (
            _norm_text(cand.dosage_form) == _norm_text(target.dosage_form)
            and _norm_text(cand.route) == _norm_text(target.route)
            and _norm_text(cand.release_type) == _norm_text(target.release_type)
        )

        if same_attrs and cand_sig == target_sig and len(target_sig) > 0:
            item = serialize_medicine_summary(cand)
            item["match_label"] = "Potential Match"
            item["match_basis"] = (
                "Exact match on active ingredients, strengths, dosage form, route, and release type."
            )

            cand_price = item["latest_price"]
            savings_percent = None
            savings_per_unit = None

            if (
                target_price
                and cand_price
                and target_price["per_unit_price"] is not None
                and cand_price["per_unit_price"] is not None
                and _norm_text(target_price["pack_unit"]) == _norm_text(cand_price["pack_unit"])
                and target_price["per_unit_price"] > 0
            ):
                diff = round(target_price["per_unit_price"] - cand_price["per_unit_price"], 2)
                pct = round((diff / target_price["per_unit_price"]) * 100, 1)
                savings_per_unit = diff
                savings_percent = pct
                if diff > 0:
                    comparison_note = f"Approx. {pct}% lower per {cand_price['pack_unit']} (sample reference)"
                elif diff < 0:
                    comparison_note = f"Approx. {abs(pct)}% higher per {cand_price['pack_unit']} (sample reference)"
                else:
                    comparison_note = f"Same per-{cand_price['pack_unit']} reference price"
            else:
                comparison_note = (
                    "Per-unit price comparison omitted because reliable comparable pack units are unavailable."
                )

            item["price_comparison"] = {
                "savings_per_unit": savings_per_unit,
                "savings_percent": savings_percent,
                "comparison_note": comparison_note,
            }
            potential_matches.append(item)

        elif target_ing_ids.intersection(cand_ing_ids):
            reasons = explain_mismatch(target, cand)
            if reasons:
                excluded = serialize_medicine_summary(cand)
                excluded["mismatch_reasons"] = reasons
                excluded_near_matches.append(excluded)

    def sort_key(m: Dict):
        lp = m.get("latest_price")
        if lp and lp.get("per_unit_price") is not None:
            return (0, lp["per_unit_price"], lp["price"], m["brand_name"].lower())
        if lp:
            return (1, lp["price"], lp["price"], m["brand_name"].lower())
        return (2, 999999.0, 999999.0, m["brand_name"].lower())

    potential_matches.sort(key=sort_key)
    excluded_near_matches.sort(key=lambda m: m["brand_name"].lower())

    return {
        "medicine": target_summary,
        "match_count": len(potential_matches),
        "potential_matches": potential_matches,
        "excluded_near_matches": excluded_near_matches,
        "matching_rules_applied": [
            "Every active ingredient must match exactly (all ingredients for combinations)",
            "Exact strength and measurement unit must match for every active ingredient",
            "Dosage form must match exactly",
            "Route of administration must match exactly",
            "Release type (e.g. Immediate Release vs Sustained Release vs Enteric Coated) must match exactly",
            "Per-unit price comparison is calculated only when reliable pack unit counts exist",
        ],
        "consultation_notice": CONSULTATION_NOTICE,
    }
