# Print, Custom Packaging & BOPP Roll-Label Prepress Checklist + Calculator

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB.svg)](./preflight_calculator.py)
[![JSON Schema Draft 2020-12](https://img.shields.io/badge/JSON_Schema-2020--12-2ea44f.svg)](./schema/prepress-job-spec.schema.json)

An open-source, zero-dependency **prepress preflight calculator**, **production checklist**, and **JSON Schema** for structural packaging designers, prepress operators, brand production managers, and wide-format signage teams.

Maintained by the prepress engineering team at **[Bozail LLC](https://bozail.com)** ([Houston commercial printing](https://bozail.com/printing/) & [custom packaging and BOPP roll labels](https://bozail.com/packaging/custom-packaging-houston/)) alongside wide-format signage workflows at **[Shop Sign](https://shopsign.net)**.

---

## Why This Exists

Over 65% of commercial print and packaging production delays stem from five preventable prepress defects:
1. Missing bleed across die-cut tabs, glue flaps, or trim edges (`0.125"` / `3.175 mm`).
2. Excess CMYK Total Area Coverage (`>300% TAC` on coated stock or `>260% TAC` on uncoated stock), causing ink setoff and bricking on press.
3. 4-color rich black applied to `<10 pt` ingredient/regulatory copy instead of `100% K` overprint, or missing **Spot White Underbase** layers on metallic/clear BOPP film.
4. Ambiguous **FINAT / TLMI Roll Unwind Direction (`#1`–`#8`)** or roll outer diameter (`OD`) exceeding an automatic label applicator's `8.0"` spindle limit.
5. Incorrect spine caliper math on perfect-bound catalogs or viewing-distance DPI mismatches on wide-format storefront signage.

This repository packages those press-room calculations into a fast Python CLI (`preflight_calculator.py`), unit-tested functions, and a machine-readable job ticket schema (`schema/prepress-job-spec.schema.json`).

---

## Quickstart CLI Usage

Requires Python `3.8+` (zero external dependencies):

```bash
# 1. Compute bleed box, live safe zone, mm equivalents, and 300 DPI pixel canvas
python3 preflight_calculator.py bleed --width 4.25 --height 6.5 --bleed 0.125 --safe 0.125 --dpi 300

# 2. Check placed raster resolution against viewing-distance acuity (handheld vs. wide-format banner)
python3 preflight_calculator.py dpi --px-width 2550 --px-height 3300 --in-width 8.5 --in-height 11.0 --distance-ft 1.0
python3 preflight_calculator.py dpi --px-width 9600 --px-height 4800 --in-width 96.0 --in-height 48.0 --distance-ft 15.0

# 3. Validate CMYK Total Area Coverage (TAC) & knockout/overprint safety
python3 preflight_calculator.py tac -c 60 -m 40 -y 40 -k 100 --substrate matte_satin_coated
python3 preflight_calculator.py tac -c 75 -m 68 -y 67 -k 90 --substrate uncoated_offset

# 4. Estimate BOPP roll-label outer diameter (OD) on a 3" core + verify Unwind #4
python3 preflight_calculator.py roll --label-height 2.25 --gap 0.125 --qty 1000 --core 3.0 --unwind 4

# 5. Calculate perfect-bound catalog spine width (PUR/EVA adhesive allowance included)
python3 preflight_calculator.py spine --pages 96 --stock 100lb_gloss_text_148gsm

# Run the unit test suite
python3 -m unittest discover -s tests -v
```

---

## Production Reference Tables

### 1. Bleed, Safe Margin & Minimum Effective DPI by Product Type

| Product Format | Standard Bleed (Each Side) | Safe Live Margin | Target Effective DPI | Typical ICC / Color Target |
| :--- | :--- | :--- | :--- | :--- |
| **Sheetfed Brochures, Flyers & Business Cards** | `0.125"` (`3.175 mm`) | `0.125"` (`3.175 mm`) | `300 DPI` (`1200 DPI` 1-bit line art) | `GRACoL2013_CRPC6` (`<=300%` TAC) |
| **Folding Cartons (`14pt–18pt SBS / Kraft`)** | `0.125"` past cut lines (keep glue flap ink-free!) | `0.125"` clear of crease scores | `300 DPI` | `CMYK` + `Pantone Solid Coated` |
| **Die-Cut BOPP / Paper Roll Labels** | `0.0625"`–`0.125"` (`1.6–3.2 mm`) | `0.0625"`–`0.10"` inside die line | `300 DPI` (barcodes `100% K` vector) | `CMYK` + `WHITE_INK` spot layer on clear/silver BOPP |
| **Corrugated Mailer Boxes (`E-Flute / B-Flute`)** | `0.25"` (`6.35 mm`) | `0.25"` clear of scores/slots | `250–300 DPI` (litho-lam) / `150–200 DPI` (digital/flexo) | `<=280%` TAC (white-top) / `<=240%` TAC (kraft) |
| **Trade-Show Backdrops & Retractable Displays** | `0.25"` (`+2.0"` bottom leader on roller) | `0.50"` | `150 DPI` at `1:1` full size | `CMYK` (`Rich Black 60/40/40/100`) |
| **Outdoor Vinyl Banners, Yard Signs & ACM Signage** | `0.25"` (`1.0"`–`2.0"` hem pocket if welded) | `0.75"`–`1.5"` clear of grommets | `100 DPI` (`10–25 ft` viewing) / `72 DPI` (`25 ft+`) | `<=270%` TAC UV/Eco-Solvent/Latex |

### 2. FINAT / TLMI Roll-Label Unwind Direction Chart (`#1`–`#8`)

Automatic bottle, jar, pouch, and carton labelers require a deterministic web exit orientation:

| Unwind # | Winding | Leading Edge Exiting Roll | Common Use Case |
| :---: | :---: | :--- | :--- |
| **`#1`** | Wound **OUT** | **Top** of artwork leads | Top-down tamp & wipe-on applicators |
| **`#2`** | Wound **OUT** | **Bottom** of artwork leads | Bottom-feed wraparound & hand dispensers |
| **`#3`** | Wound **OUT** | **Right** edge of artwork leads | Right-hand rotary bottle/jar wraparound labelers |
| **`#4`** | Wound **OUT** | **Left** edge of artwork leads | Most US semi-automatic & inline cylindrical bottle labelers |
| **`#5`–`#8`** | Wound **IN** | Top (`#5`), Bottom (`#6`), Right (`#7`), Left (`#8`) | Specialized inside-wound thermal/pharmaceutical spindles |

> **Die-Cut Corner Radius Tip:** Specify a minimum `0.0625"` (`1/16"`) corner radius on rectangular BOPP roll labels so high-speed matrix stripping does not snap the liner web.

### 3. Dieline & Specialty Finishing Layer Naming Convention (`PDF/X-4`)

Keep structural and finishing plates on **separate non-printing / spot-color vector layers** above `Artwork` with **Overprint Stroke / Fill** enabled so they never knock out underlying CMYK ink:

- `DIELINE_THRU_CUT` — `0.5 pt` solid stroke, Spot Color `100% Magenta`, **Overprint Stroke = ON**
- `DIELINE_CREASE` — `0.5 pt` dashed stroke, Spot Color `100% Cyan`, **Overprint Stroke = ON**
- `GLUE_FREE_ZONE` — Hatched area knocked out of both CMYK and UV/aqueous coating so folding-carton side-seam adhesive bonds to raw fiber
- `SPOT_UV` — `100% Spot Color` vector mask (`>=0.5 pt` minimum line weight; keep `0.0625"` away from fold scores to prevent UV cracking)
- `FOIL_STAMP` — `100% Spot Color` vector mask for hot-stamped gold/silver/holographic foil
- `WHITE_UNDERBASE` — `100% Spot Color` under opaque graphics on clear or metallic silver BOPP labels (`0.004"`–`0.006"` choke recommended under dark strokes)

---

## JSON Schema for Automated Prepress Intake

See [`schema/prepress-job-spec.schema.json`](./schema/prepress-job-spec.schema.json) and ready-to-validate examples in [`examples/`](./examples/):
- [`examples/folding-carton-300gsm.json`](./examples/folding-carton-300gsm.json) — `16pt C2S SBS` folding carton with Spot UV + Hot Foil Stamp
- [`examples/bopp-roll-label-unwind4.json`](./examples/bopp-roll-label-unwind4.json) — `2.0 mil` Metallic Silver BOPP roll label (`Unwind #4`, `3"` core, White Ink Underbase)

---

## Maintainers & Production Resources

- **[Bozail LLC — Commercial Printing & Prepress (`Suite 198`)](https://bozail.com/printing/)** — Sheetfed & digital commercial printing, booklets, catalogs, and presentation collateral (`7011 Harwin Dr, Suite 198, Houston, TX 77036` · `(713) 766-9062` · [bozail.com](https://bozail.com))
- **[Bozail Custom Packaging & BOPP Roll Labels](https://bozail.com/packaging/custom-packaging-houston/)** — Custom folding cartons, litho-laminated corrugated mailers, stand-up pouches, and waterproof BOPP roll labels
- **[Shop Sign — Wide-Format Signage & Banners (`Suite 198-C`)](https://shopsign.net)** — Storefront channel letters, ACM panels, coroplast yard signs, trade-show displays, and direct-to-press wide-format graphics (`7011 Harwin Dr, Suite 198-C, Houston, TX 77036` · `(713) 766-6687`)

## License

Released under the [MIT License](./LICENSE).
