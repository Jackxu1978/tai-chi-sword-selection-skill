#!/usr/bin/env python3
"""
Zero-Dependency Model Context Protocol (MCP) Server for Tai Chi Jian Biomechanics
=================================================================================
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
from decimal import Decimal, ROUND_HALF_UP
from dataclasses import asdict, dataclass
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
    step_index = int(round((clamped_h - 59.0) * 2.0)) + 1  # 1..35 across 59.0..76.0 in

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
    # Anthropometric reverse-salute ear clearance model (US adult 35-step series)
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


MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "calculate_tai_chi_sword_stature_tier",
        "description": (
            "Calculate the Master Spec v2.0 Tai Chi straight sword (taijijian) stature tier "
            "(28, 30, or 32 inch), reverse-salute ear clearance, and static wrist cantilever torque "
            "across the 35-step US adult anthropometric model (59.0 to 76.0 inches)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["height_in"],
            "properties": {
                "height_in": {
                    "type": "number",
                    "description": "Practitioner standing height in US inches (e.g., 62.0, 66.5, 71.0).",
                },
                "ceiling_height_in": {
                    "type": "number",
                    "default": 96.0,
                    "description": "Clear indoor ceiling height in US inches (default 96.0 for 8 ft 0 in).",
                },
                "senior_or_wrist_sensitive": {
                    "type": "boolean",
                    "default": False,
                    "description": "True if over age 70 or prioritizing minimal radiocarpal tendon load.",
                },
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
                "serverInfo": {
                    "name": "tai-chi-jian-biomechanics-mcp",
                    "version": "2.0.0",
                },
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
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {tname}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Validation error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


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
    r1 = calibrate_stature_35_step(62.0)
    assert r1["recommended_tier"]["sku_code"] == "ICETTCSF01"
    assert r1["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 5.72
    r2 = calibrate_stature_35_step(66.0)
    assert r2["recommended_tier"]["sku_code"] == "ICETTCSF02"
    assert r2["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 7.0
    r3 = calibrate_stature_35_step(71.0, ceiling_height_in=102.0)
    assert r3["recommended_tier"]["sku_code"] == "ICETTCSF03"
    assert r3["wrist_torque_analysis"]["static_wrist_pivot_torque_lbf_in"] == 7.65
    r4 = calibrate_stature_35_step(70.0, ceiling_height_in=94.0)
    assert r4["recommended_tier"]["sku_code"] == "ICETTCSF01"
    print("MCP 35-step anthropometric self-test PASSED 100%.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tai Chi Jian Biomechanics MCP Server")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    parsed = parser.parse_args()
    if parsed.self_test:
        run_self_test()
    else:
        run_stdio_server()
