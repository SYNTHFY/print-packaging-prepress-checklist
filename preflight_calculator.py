#!/usr/bin/env python3
"""
preflight_calculator.py — Open-Source Print & Custom Packaging Prepress Preflight Calculator
Maintained by Bozail LLC (https://bozail.com) — Commercial Printing, Custom Packaging & BOPP Labels (Houston, TX).
License: MIT
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

# Industry-standard CMYK Total Area Coverage (TAC / Total Ink Limit) ceilings by substrate
SUBSTRATE_MAX_TAC: Dict[str, int] = {
    "gloss_coated_sheetfed": 320,
    "matte_satin_coated": 300,
    "uncoated_offset": 260,
    "corrugated_white_top": 280,
    "corrugated_kraft_flexo": 240,
    "bopp_film_white_clear_metallic": 300,
    "vinyl_banner_wide_format": 270,
    "newsprint_coldset": 240,
}

# Paper caliper lookup in inches per sheet (2 pages per leaf)
PAPER_CALIPER_INCHES: Dict[str, float] = {
    "80lb_gloss_text_120gsm": 0.0038,
    "100lb_gloss_text_148gsm": 0.0046,
    "70lb_uncoated_offset_104gsm": 0.0048,
    "80lb_uncoated_offset_118gsm": 0.0055,
    "80lb_gloss_cover_216gsm": 0.0075,
    "100lb_gloss_cover_270gsm": 0.0095,
    "14pt_c1s_c2s_board_300gsm": 0.0140,
    "16pt_c2s_board_350gsm": 0.0160,
}

# Finat / TLMI standard roll-label unwind chart (#1 through #8)
UNWIND_DIRECTIONS: Dict[int, str] = {
    1: "Top off first — wound OUT (copy reads upright as web exits top of roll)",
    2: "Bottom off first — wound OUT (copy foot leads as web exits roll)",
    3: "Right side off first — wound OUT (right edge of label leads)",
    4: "Left side off first — wound OUT (left edge of label leads; most common automatic applicator orientation)",
    5: "Top off first — wound IN (adhesive faces outward; copy top leads)",
    6: "Bottom off first — wound IN (adhesive faces outward; copy bottom leads)",
    7: "Right side off first — wound IN (adhesive faces outward; right edge leads)",
    8: "Left side off first — wound IN (adhesive faces outward; left edge leads)",
}


@dataclass
class PrepressDimensions:
    trim_width_in: float
    trim_height_in: float
    bleed_in: float
    safe_margin_in: float
    dpi: int
    bleed_box_width_in: float
    bleed_box_height_in: float
    bleed_box_width_mm: float
    bleed_box_height_mm: float
    safe_box_width_in: float
    safe_box_height_in: float
    bleed_box_width_px: int
    bleed_box_height_px: int
    trim_width_px: int
    trim_height_px: int


def calculate_bleed_and_canvas(
    trim_width_in: float,
    trim_height_in: float,
    bleed_in: float = 0.125,
    safe_margin_in: float = 0.125,
    dpi: int = 300,
) -> PrepressDimensions:
    """Compute bleed box, trim box, live safe area, metric mm equivalents, and raster pixel dimensions."""
    if trim_width_in <= 0 or trim_height_in <= 0:
        raise ValueError("Trim width and height must be positive.")
    if bleed_in < 0 or safe_margin_in < 0:
        raise ValueError("Bleed and safe margin must be non-negative.")
    if safe_margin_in * 2 >= min(trim_width_in, trim_height_in):
        raise ValueError("Safe margin exceeds half of trim dimension.")
    if dpi <= 0:
        raise ValueError("DPI must be positive.")

    bw_in = round(trim_width_in + 2.0 * bleed_in, 4)
    bh_in = round(trim_height_in + 2.0 * bleed_in, 4)
    sw_in = round(trim_width_in - 2.0 * safe_margin_in, 4)
    sh_in = round(trim_height_in - 2.0 * safe_margin_in, 4)

    return PrepressDimensions(
        trim_width_in=trim_width_in,
        trim_height_in=trim_height_in,
        bleed_in=bleed_in,
        safe_margin_in=safe_margin_in,
        dpi=dpi,
        bleed_box_width_in=bw_in,
        bleed_box_height_in=bh_in,
        bleed_box_width_mm=round(bw_in * 25.4, 2),
        bleed_box_height_mm=round(bh_in * 25.4, 2),
        safe_box_width_in=sw_in,
        safe_box_height_in=sh_in,
        bleed_box_width_px=int(round(bw_in * dpi)),
        bleed_box_height_px=int(round(bh_in * dpi)),
        trim_width_px=int(round(trim_width_in * dpi)),
        trim_height_px=int(round(trim_height_in * dpi)),
    )


def minimum_recommended_dpi(viewing_distance_ft: float) -> int:
    """
    Human visual acuity rule-of-thumb for commercial print & wide-format signage:
      - <= 1.5 ft (handheld packaging, labels, brochures, business cards): 300 DPI
      - 1.5 - 4 ft (countertop displays, posters, retail POP): 200 DPI
      - 4 - 10 ft (trade show backdrops, retractable banners, wall murals): 150 DPI
      - 10 - 25 ft (yard signs, storefront banners, ACM/coroplast signage): 100 DPI
      - > 25 ft (highway/building wraps, monument/pylon graphics): 72 DPI
    """
    if viewing_distance_ft <= 0:
        raise ValueError("Viewing distance must be positive.")
    if viewing_distance_ft <= 1.5:
        return 300
    if viewing_distance_ft <= 4.0:
        return 200
    if viewing_distance_ft <= 10.0:
        return 150
    if viewing_distance_ft <= 25.0:
        return 100
    return 72


def effective_dpi_check(
    image_width_px: int,
    image_height_px: int,
    placed_width_in: float,
    placed_height_in: float,
    viewing_distance_ft: float = 1.0,
) -> Dict[str, object]:
    """Evaluate placed raster resolution against recommended DPI for target viewing distance."""
    if min(image_width_px, image_height_px) <= 0 or min(placed_width_in, placed_height_in) <= 0:
        raise ValueError("Image pixel dimensions and placed print dimensions must be positive.")
    eff_x = image_width_px / placed_width_in
    eff_y = image_height_px / placed_height_in
    eff_min = round(min(eff_x, eff_y), 1)
    req_dpi = minimum_recommended_dpi(viewing_distance_ft)
    aspect_mismatch = abs((image_width_px / image_height_px) - (placed_width_in / placed_height_in)) > 0.03
    status = "PASS" if eff_min >= req_dpi and not aspect_mismatch else ("WARN" if eff_min >= req_dpi * 0.8 else "FAIL")
    notes: List[str] = []
    if eff_min < req_dpi:
        notes.append(f"Effective resolution ({eff_min} DPI) is below {req_dpi} DPI target for {viewing_distance_ft} ft viewing.")
    if aspect_mismatch:
        notes.append("Non-proportional scaling detected (>3% aspect ratio drift between pixels and placed inches).")
    if not notes:
        notes.append(f"Resolution ({eff_min} DPI) meets or exceeds {req_dpi} DPI preflight standard.")
    return {
        "effective_dpi_x": round(eff_x, 1),
        "effective_dpi_y": round(eff_y, 1),
        "effective_dpi_min": eff_min,
        "recommended_min_dpi": req_dpi,
        "aspect_ratio_warning": aspect_mismatch,
        "status": status,
        "notes": notes,
    }


def check_cmyk_tac(c: float, m: float, y: float, k: float, substrate: str = "matte_satin_coated", is_small_body_text: bool = False) -> Dict[str, object]:
    """Validate CMYK ink coverage against substrate drying/setoff limits and knockout rules."""
    for ch_name, val in (("C", c), ("M", m), ("Y", y), ("K", k)):
        if not (0.0 <= val <= 100.0):
            raise ValueError(f"{ch_name} channel must be between 0 and 100.")
    if substrate not in SUBSTRATE_MAX_TAC:
        raise ValueError(f"Unknown substrate '{substrate}'. Valid keys: {', '.join(sorted(SUBSTRATE_MAX_TAC))}")

    tac = round(c + m + y + k, 1)
    limit = SUBSTRATE_MAX_TAC[substrate]
    warnings: List[str] = []
    status = "PASS"

    if tac > limit:
        status = "FAIL"
        warnings.append(
            f"Total Area Coverage ({tac}%) exceeds {limit}% maximum for '{substrate}' — risk of ink setoff, muddying, or slow drying. Convert with an ICC profile capped at {limit}% TAC."
        )
    if is_small_body_text and k > 80 and (c > 0 or m > 0 or y > 0):
        status = "FAIL" if status == "PASS" else status
        warnings.append("Small body text (<10pt) uses 4-color rich black; set body copy to 0C/0M/0Y/100K (overprint) to avoid plate/head misregistration halos.")
    if not is_small_body_text and k == 100 and c == 0 and m == 0 and y == 0:
        warnings.append("Large solid areas using 100K alone may print dark charcoal; for large solid fills use Rich Black (60C / 40M / 40Y / 100K = 240% TAC).")

    return {
        "cmyk": {"C": c, "M": m, "Y": y, "K": k},
        "total_area_coverage_pct": tac,
        "substrate": substrate,
        "max_allowed_tac_pct": limit,
        "status": status,
        "notes": warnings or [f"CMYK Total Area Coverage ({tac}%) is safely within {limit}% limit for '{substrate}'."],
    }


def perfect_bound_spine_width(
    interior_page_count: int,
    interior_stock: str = "100lb_gloss_text_148gsm",
    cover_caliper_in: float = 0.010,
) -> Dict[str, object]:
    """Calculate perfect-bound book/catalog spine width from interior page count and paper caliper."""
    if interior_page_count < 24 or interior_page_count % 2 != 0:
        raise ValueError("Perfect-bound interior page count must be an even integer >= 24.")
    if interior_stock not in PAPER_CALIPER_INCHES:
        raise ValueError(f"Unknown stock '{interior_stock}'. Valid keys: {', '.join(sorted(PAPER_CALIPER_INCHES))}")

    sheets = interior_page_count // 2
    caliper = PAPER_CALIPER_INCHES[interior_stock]
    glue_allowance_in = 0.030  # PUR / EVA spine adhesive film + micro-roughening allowance
    spine_in = round(sheets * caliper + glue_allowance_in, 4)
    spine_mm = round(spine_in * 25.4, 2)
    return {
        "interior_pages": interior_page_count,
        "sheets": sheets,
        "interior_stock": interior_stock,
        "sheet_caliper_in": caliper,
        "spine_width_in": spine_in,
        "spine_width_mm": spine_mm,
        "recommended_hinge_score_offset_in": 0.25,
        "cover_caliper_in": cover_caliper_in,
    }


def bopp_roll_label_estimate(
    label_height_along_web_in: float,
    gap_between_labels_in: float = 0.125,
    labels_per_roll: int = 1000,
    core_inner_diameter_in: float = 3.0,
    core_wall_thickness_in: float = 0.125,
    total_web_caliper_in: float = 0.0056,
    unwind_direction: int = 4,
) -> Dict[str, object]:
    """Estimate finished BOPP label roll outer diameter (OD) and validate applicator unwind chart #1-#8."""
    if label_height_along_web_in <= 0 or gap_between_labels_in <= 0 or labels_per_roll <= 0:
        raise ValueError("Label repeat dimensions and quantity per roll must be positive.")
    if unwind_direction not in UNWIND_DIRECTIONS:
        raise ValueError("Unwind direction must be an integer 1 through 8 (FINAT/TLMI standard).")

    repeat_in = label_height_along_web_in + gap_between_labels_in
    total_web_length_in = repeat_in * labels_per_roll
    core_od_in = core_inner_diameter_in + 2.0 * core_wall_thickness_in
    # Archimedean spiral area approximation: pi/4 * (OD^2 - core_od^2) = length * caliper
    roll_od_in = math.sqrt(core_od_in ** 2 + (4.0 * total_web_length_in * total_web_caliper_in) / math.pi)

    return {
        "labels_per_roll": labels_per_roll,
        "repeat_length_in": round(repeat_in, 4),
        "total_web_length_ft": round(total_web_length_in / 12.0, 2),
        "core_inner_diameter_in": core_inner_diameter_in,
        "estimated_roll_outer_diameter_in": round(roll_od_in, 2),
        "estimated_roll_outer_diameter_mm": round(roll_od_in * 25.4, 1),
        "fits_standard_8in_applicator_max_od": roll_od_in <= 8.0,
        "unwind_direction": unwind_direction,
        "unwind_description": UNWIND_DIRECTIONS[unwind_direction],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Prepress Bleed, DPI, CMYK TAC & BOPP Roll-Label Calculator")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bleed = sub.add_parser("bleed", help="Compute bleed box, safe zone, and pixel dimensions")
    p_bleed.add_argument("--width", type=float, required=True, help="Trim width in inches")
    p_bleed.add_argument("--height", type=float, required=True, help="Trim height in inches")
    p_bleed.add_argument("--bleed", type=float, default=0.125, help="Bleed per side in inches (default: 0.125)")
    p_bleed.add_argument("--safe", type=float, default=0.125, help="Safe margin inside trim in inches (default: 0.125)")
    p_bleed.add_argument("--dpi", type=int, default=300, help="Target raster DPI (default: 300)")

    p_dpi = sub.add_parser("dpi", help="Verify effective DPI at target print size and viewing distance")
    p_dpi.add_argument("--px-width", type=int, required=True)
    p_dpi.add_argument("--px-height", type=int, required=True)
    p_dpi.add_argument("--in-width", type=float, required=True)
    p_dpi.add_argument("--in-height", type=float, required=True)
    p_dpi.add_argument("--distance-ft", type=float, default=1.0)

    p_tac = sub.add_parser("tac", help="Validate CMYK Total Area Coverage (ink density)")
    p_tac.add_argument("-c", type=float, required=True)
    p_tac.add_argument("-m", type=float, required=True)
    p_tac.add_argument("-y", type=float, required=True)
    p_tac.add_argument("-k", type=float, required=True)
    p_tac.add_argument("--substrate", default="matte_satin_coated", choices=sorted(SUBSTRATE_MAX_TAC))
    p_tac.add_argument("--body-text", action="store_true")

    p_roll = sub.add_parser("roll", help="Estimate BOPP roll-label outer diameter and unwind spec")
    p_roll.add_argument("--label-height", type=float, required=True, help="Label dimension along web direction (inches)")
    p_roll.add_argument("--gap", type=float, default=0.125)
    p_roll.add_argument("--qty", type=int, default=1000)
    p_roll.add_argument("--core", type=float, default=3.0)
    p_roll.add_argument("--unwind", type=int, default=4, choices=range(1, 9))

    p_spine = sub.add_parser("spine", help="Calculate perfect-bound catalog/book spine width")
    p_spine.add_argument("--pages", type=int, required=True)
    p_spine.add_argument("--stock", default="100lb_gloss_text_148gsm", choices=sorted(PAPER_CALIPER_INCHES))

    args = parser.parse_args(argv)
    if args.command == "bleed":
        res = asdict(calculate_bleed_and_canvas(args.width, args.height, args.bleed, args.safe, args.dpi))
    elif args.command == "dpi":
        res = effective_dpi_check(args.px_width, args.px_height, args.in_width, args.in_height, args.distance_ft)
    elif args.command == "tac":
        res = check_cmyk_tac(args.c, args.m, args.y, args.k, args.substrate, args.body_text)
    elif args.command == "roll":
        res = bopp_roll_label_estimate(args.label_height, args.gap, args.qty, args.core, unwind_direction=args.unwind)
    else:
        res = perfect_bound_spine_width(args.pages, args.stock)

    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
