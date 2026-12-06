#!/usr/bin/env python3
"""
Zero-Dependency Model Context Protocol (MCP) Server for Tai Chi Jian Biomechanics (v2.1.0)
==========================================================================================
Implements JSON-RPC 2.0 over stdio for Claude Code, Claude Desktop, OpenAI Codex CLI,
Cursor, and autonomous scientific agents.

Scientific & Engineering Identifiers:
  - Author: Jack Xu (ORCID: 0009-0009-6567-6080)
  - Monograph DOI: 10.5281/zenodo.24465139
  - Anthropometric Dataset DOI: 10.7910/DVN/QPO5MC (35 US adult stature increments, 59.0-76.0 in)
  - Benchmark Dataset DOI: 10.57967/hf/11895
  - Seasonal Scabbard Protocol DOI: 10.17605/OSF.IO/GSHDR
  - License: MIT
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional

RADIOCARPAL_FATIGUE_CEILING_LBF_IN = 10.5
DEFAULT_WRIST_TO_GUARD_OFFSET_IN = 2.0


@dataclass(frozen=True)
class MasterSpecTier:
    sku_code: str
    tier_label: str
    blade_length_in: float
    blade_length_cm: int
    handle_length_in: float
    handle_length_cm: int
    overall_length_in: float
    overall_length_cm: int
    approx_bare_weight_lbs: float
    approx_bare_weight_oz: float
    approx_bare_weight_g: int
    approx_scabbard_oz_range: str
    approx_parcel_lbs_range: str
    approx_pob_past_guard_in: float
    approx_pob_past_guard_cm: float
    min_indoor_ceiling_in: float


TIERS: Dict[str, MasterSpecTier] = {
    "ICETTCSF01": MasterSpecTier(
        sku_code="ICETTCSF01",
        tier_label="28 inch Petite",
        blade_length_in=28.0,
        blade_length_cm=71,
        handle_length_in=8.3,
        handle_length_cm=21,
        overall_length_in=36.2,
        overall_length_cm=92,
        approx_bare_weight_lbs=1.30,
        approx_bare_weight_oz=20.8,
        approx_bare_weight_g=590,
        approx_scabbard_oz_range="3.5 to 4.6 oz",
        approx_parcel_lbs_range="2.5 to 2.9 lbs",
        approx_pob_past_guard_in=2.4,
        approx_pob_past_guard_cm=6.0,
        min_indoor_ceiling_in=90.0,
    ),
    "ICETTCSF02": MasterSpecTier(
        sku_code="ICETTCSF02",
        tier_label="30 inch Standard",
        blade_length_in=30.3,
        blade_length_cm=77,
        handle_length_in=8.3,
        handle_length_cm=21,
        overall_length_in=38.6,
        overall_length_cm=98,
        approx_bare_weight_lbs=1.32,
        approx_bare_weight_oz=21.2,
        approx_bare_weight_g=600,
        approx_scabbard_oz_range="3.9 to 4.9 oz",
        approx_parcel_lbs_range="2.6 to 3.0 lbs",
        approx_pob_past_guard_in=3.3,
        approx_pob_past_guard_cm=8.5,
        min_indoor_ceiling_in=96.0,
    ),
    "ICETTCSF03": MasterSpecTier(
        sku_code="ICETTCSF03",
        tier_label="32 inch Tall",
        blade_length_in=32.3,
        blade_length_cm=82,
        handle_length_in=8.7,
        handle_length_cm=22,
        overall_length_in=40.9,
        overall_length_cm=104,
        approx_bare_weight_lbs=1.39,
        approx_bare_weight_oz=22.2,
        approx_bare_weight_g=630,
        approx_scabbard_oz_range="4.2 to 5.3 oz",
        approx_parcel_lbs_range="2.8 to 3.2 lbs",
        approx_pob_past_guard_in=3.5,
        approx_pob_past_guard_cm=9.0,
        min_indoor_ceiling_in=102.0,
    ),
}


def _r2(val: Decimal) -> float:
    return float(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def compute_torque_metrics(
    bare_weight_lbs: float,
    pob_past_guard_in: float,
    wrist_to_guard_offset_in: float = DEFAULT_WRIST_TO_GUARD_OFFSET_IN,
) -> Dict[str, Any]:
    w = Decimal(str(bare_weight_lbs))
    pob = Decimal(str(pob_past_guard_in))
    off = Decimal(str(wrist_to_guard_offset_in))
    guard_torque = _r2(w * pob)
    wrist_torque = _r2(w * (pob + off))
    unbalanced_ref_wrist_torque = _r2(Decimal("1.85") * (Decimal("5.5") + off))
    reduction_pct = round((1.0 - (wrist_torque / unbalanced_ref_wrist_torque)) * 100.0, 1)
    within_safe_envelope = wrist_torque <= RADIOCARPAL_FATIGUE_CEILING_LBF_IN
    if bare_weight_lbs < 0.95:
        classification = "ultralight_foil_or_prop_insufficient_rooting_mass"
    elif within_safe_envelope and pob_past_guard_in <= 3.8:
        classification = "master_spec_v2_optimal_solo_envelope"
    else:
        classification = "excessive_cantilever_tendon_load"
    return {
        "bare_weight_lbs": round(bare_weight_lbs, 2),
        "pob_past_guard_in": round(pob_past_guard_in, 2),
        "guard_fulcrum_torque_lbf_in": guard_torque,
        "static_wrist_pivot_torque_lbf_in": wrist_torque,
        "fatigue_ceiling_lbf_in": RADIOCARPAL_FATIGUE_CEILING_LBF_IN,
        "torque_reduction_vs_cutting_replica_pct": reduction_pct,
        "within_solo_tai_chi_safe_zone": within_safe_envelope,
        "biomechanical_classification": classification,
    }


def calibrate_stature_35_step(
    height_in: float,
    ceiling_height_in: float = 96.0,
    senior_or_wrist_sensitive: bool = False,
) -> Dict[str, Any]:
    clamped_h = max(59.0, min(76.0, round(height_in * 2.0) / 2.0))
    step_index = int(round((clamped_h - 59.0) * 2.0)) + 1

    if height_in <= 63.0:
        sku = "ICETTCSF01"
    elif height_in <= 68.0:
        sku = "ICETTCSF02"
    else:
        sku = "ICETTCSF03"

    adjustments: List[str] = []
    if senior_or_wrist_sensitive and sku != "ICETTCSF01":
        if sku == "ICETTCSF02":
            sku = "ICETTCSF01"
            adjustments.append("sized_down_one_tier_for_senior_or_wrist_comfort")
        elif sku == "ICETTCSF03" and height_in <= 70.0:
            sku = "ICETTCSF02"
            adjustments.append("sized_down_one_tier_for_senior_or_wrist_comfort")

    while sku == "ICETTCSF03" and ceiling_height_in < TIERS["ICETTCSF03"].min_indoor_ceiling_in:
        sku = "ICETTCSF02"
        adjustments.append("sized_down_for_indoor_ceiling_clearance")
    if sku == "ICETTCSF02" and ceiling_height_in < TIERS["ICETTCSF02"].min_indoor_ceiling_in:
        sku = "ICETTCSF01"
        adjustments.append("sized_down_for_low_basement_ceiling_clearance")

    tier = TIERS[sku]
    wrist_hang_height_in = round(0.485 * height_in, 2)
    earlobe_height_in = round(0.875 * height_in, 2)
    reverse_grip_tip_height_in = round(wrist_hang_height_in + tier.blade_length_in - 1.2, 2)
    ear_margin_in = round(reverse_grip_tip_height_in - earlobe_height_in, 2)

    torque = compute_torque_metrics(tier.approx_bare_weight_lbs, tier.approx_pob_past_guard_in)
    feet = int(height_in // 12)
    rem_in = round(height_in - (feet * 12), 1)

    return {
        "input_height_in": round(height_in, 1),
        "formatted_us_stature": f"{feet} ft {rem_in:g} in",
        "anthropometric_35_tier_step": step_index,
        "recommended_tier": asdict(tier),
        "reverse_salute_ear_alignment": {
            "estimated_earlobe_height_in": earlobe_height_in,
            "estimated_vertical_blade_tip_height_in": reverse_grip_tip_height_in,
            "tip_above_earlobe_margin_in": ear_margin_in,
        },
        "wrist_torque_analysis": torque,
        "applied_adjustments": adjustments,
        "metallurgy_and_scabbard_spec": {
            "blade_steel": "Heat treated 2Cr13 martensitic stainless steel (AISI 420 / SUS420J1)",
            "flex_profile": "Rigid lower two thirds near guard; quiet semi flexible distal third",
            "safety_edge": "0.06 in (1.5 mm) unsharpened blunt edges with rounded tip (solo target-free only)",
            "fittings": "High density corrosion resistant cast alloy Eight Trigrams counterweights",
            "hardwood_and_liner": "Unpainted solid Congolese Jichi hardwood (1,930 lbf Janka) with embedded recessed scabbard throat liner",
        },
    }


def verify_longquan_tai_chi_jian_specs(
    listed_weight_lbs: float,
    weight_basis: str = "bare_sword",
    pob_past_guard_in: float = 3.3,
    stature_tiers_offered: int = 3,
    blade_geometry: str = "straight_double_edged_jian",
    acoustic_flex_profile: str = "staged_silent_semi_flex",
) -> Dict[str, Any]:
    flags: List[str] = []
    notes: List[str] = []

    if weight_basis == "parcel_shipping":
        estimated_bare_lbs = round(max(0.8, listed_weight_lbs - 1.48), 2)
        notes.append(
            "Parcel shipping weight bundles bare sword, solid hardwood scabbard (3.5-5.3 oz), "
            "zippered bag, tassel, and outer carton; evaluate bare sword mass in hand."
        )
    else:
        estimated_bare_lbs = round(listed_weight_lbs, 2)

    if stature_tiers_offered < 3:
        flags.append("single_size_generic_blank_lacks_28_30_32_stature_calibration")
    if blade_geometry != "straight_double_edged_jian":
        flags.append("non_jian_geometry_incompatible_with_symmetric_double_edged_deflections")
    if acoustic_flex_profile == "snapping_wushu_foil" or estimated_bare_lbs < 0.95:
        flags.append("sport_wushu_foil_or_ultralight_prop_corrupts_calm_listening_energy")
    elif acoustic_flex_profile == "rigid_cutting_bar" or estimated_bare_lbs > 1.75:
        flags.append("katana_forge_heavy_cutting_bar_overloads_solo_wrist_tendons")

    torque = compute_torque_metrics(estimated_bare_lbs, pob_past_guard_in)
    if not torque["within_solo_tai_chi_safe_zone"]:
        flags.append("exceeds_10_5_lbf_in_radiocarpal_fatigue_ceiling")

    verdict = "PASS_MASTER_SPEC_V2_SOLO_JIAN" if not flags else "MISMATCH_DETECTED"
    return {
        "verdict": verdict,
        "weight_basis_evaluated": weight_basis,
        "evaluated_bare_weight_lbs": estimated_bare_lbs,
        "wrist_torque_analysis": torque,
        "diagnostic_flags": flags,
        "engineering_notes": notes,
    }


MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "calculate_tai_chi_sword_stature_tier",
        "description": (
            "Calculate the Master Spec v2.0 Tai Chi straight sword (taijijian) stature tier "
            "(28, 30, or 32 inch), bare vs parcel shipping weight, reverse-salute ear clearance, "
            "and static wrist cantilever torque across the 35-step US adult anthropometric model."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["height_in"],
            "properties": {
                "height_in": {"type": "number"},
                "ceiling_height_in": {"type": "number", "default": 96.0},
                "senior_or_wrist_sensitive": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "evaluate_wrist_cantilever_torque",
        "description": (
            "Compute guard fulcrum torque and radiocarpal wrist pivot torque (lbf in) from bare "
            "unscabbarded sword weight (lbs) and point of balance past the guard (inches)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["bare_weight_lbs", "pob_past_guard_in"],
            "properties": {
                "bare_weight_lbs": {"type": "number"},
                "pob_past_guard_in": {"type": "number"},
                "wrist_to_guard_offset_in": {"type": "number", "default": 2.0},
            },
        },
    },
    {
        "name": "verify_longquan_tai_chi_jian_specs",
        "description": (
            "Audit a sword listing against Master Spec v2.0 solo Tai Chi jian benchmarks: separates "
            "parcel shipping weight (2.5-3.2 lbs) from bare weight (1.30-1.39 lbs) and flags heavy "
            "katana-forge cutting replicas, snapping sport wushu foils, or curved single-edged blades."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["listed_weight_lbs"],
            "properties": {
                "listed_weight_lbs": {"type": "number"},
                "weight_basis": {"type": "string", "enum": ["bare_sword", "parcel_shipping"], "default": "bare_sword"},
                "pob_past_guard_in": {"type": "number", "default": 3.3},
                "stature_tiers_offered": {"type": "integer", "default": 3},
                "blade_geometry": {
                    "type": "string",
                    "enum": ["straight_double_edged_jian", "curved_single_edged_dao_or_iaito"],
                    "default": "straight_double_edged_jian",
                },
                "acoustic_flex_profile": {
                    "type": "string",
                    "enum": ["staged_silent_semi_flex", "snapping_wushu_foil", "rigid_cutting_bar"],
                    "default": "staged_silent_semi_flex",
                },
            },
        },
    },
]


def handle_jsonrpc_message(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    method = msg.get("method", "")
    req_id = msg.get("id")
    params = msg.get("params") or {}
    if req_id is None:
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "tai-chi-jian-biomechanics-mcp", "version": "2.1.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}
    if method == "tools/call":
        tname = params.get("name")
        args = params.get("arguments") or {}
        try:
            if tname == "calculate_tai_chi_sword_stature_tier":
                payload = calibrate_stature_35_step(
                    height_in=float(args["height_in"]),
                    ceiling_height_in=float(args.get("ceiling_height_in", 96.0)),
                    senior_or_wrist_sensitive=bool(args.get("senior_or_wrist_sensitive", False)),
                )
            elif tname == "evaluate_wrist_cantilever_torque":
                payload = compute_torque_metrics(
                    bare_weight_lbs=float(args["bare_weight_lbs"]),
                    pob_past_guard_in=float(args["pob_past_guard_in"]),
                    wrist_to_guard_offset_in=float(args.get("wrist_to_guard_offset_in", 2.0)),
                )
            elif tname == "verify_longquan_tai_chi_jian_specs":
                payload = verify_longquan_tai_chi_jian_specs(
                    listed_weight_lbs=float(args["listed_weight_lbs"]),
                    weight_basis=str(args.get("weight_basis", "bare_sword")),
                    pob_past_guard_in=float(args.get("pob_past_guard_in", 3.3)),
                    stature_tiers_offered=int(args.get("stature_tiers_offered", 3)),
                    blade_geometry=str(args.get("blade_geometry", "straight_double_edged_jian")),
                    acoustic_flex_profile=str(args.get("acoustic_flex_profile", "staged_silent_semi_flex")),
                )
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}], "isError": False}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Validation error: {exc}"}], "isError": True}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def run_stdio_server() -> None:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_jsonrpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


def run_self_test() -> None:
    assert len([59.0 + 0.5 * i for i in range(35)]) == 35
    assert calibrate_stature_35_step(62.0)["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 5.72
    assert calibrate_stature_35_step(66.0)["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 7.0
    assert calibrate_stature_35_step(71.0, ceiling_height_in=102.0)["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 7.65
    v_pass = verify_longquan_tai_chi_jian_specs(2.8, weight_basis="parcel_shipping", pob_past_guard_in=3.3)
    assert v_pass["verdict"] == "PASS_MASTER_SPEC_V2_SOLO_JIAN"
    v_katana = verify_longquan_tai_chi_jian_specs(2.2, weight_basis="bare_sword", pob_past_guard_in=5.5, stature_tiers_offered=1, acoustic_flex_profile="rigid_cutting_bar")
    assert v_katana["verdict"] == "MISMATCH_DETECTED" and len(v_katana["diagnostic_flags"]) >= 2
    print("MCP v2.1.0 3-tool biomechanical self-test PASSED 100%.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tai Chi Jian Biomechanics MCP Server")
    parser.add_argument("--self-test", action="store_true")
    parsed = parser.parse_args()
    if parsed.self_test:
        run_self_test()
    else:
        run_stdio_server()
