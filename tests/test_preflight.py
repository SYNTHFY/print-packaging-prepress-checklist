import unittest
from preflight_calculator import (
    bopp_roll_label_estimate,
    calculate_bleed_and_canvas,
    check_cmyk_tac,
    effective_dpi_check,
    perfect_bound_spine_width,
)


class TestPreflightCalculator(unittest.TestCase):
    def test_bleed_and_canvas(self):
        res = calculate_bleed_and_canvas(3.5, 2.0, bleed_in=0.125, safe_margin_in=0.125, dpi=300)
        self.assertEqual(res.bleed_box_width_in, 3.75)
        self.assertEqual(res.bleed_box_height_in, 2.25)
        self.assertEqual(res.bleed_box_width_px, 1125)
        self.assertEqual(res.bleed_box_height_px, 675)
        self.assertEqual(res.safe_box_width_in, 3.25)

    def test_effective_dpi_pass_and_wide_format(self):
        handheld = effective_dpi_check(1800, 1200, 6.0, 4.0, viewing_distance_ft=1.0)
        self.assertEqual(handheld["status"], "PASS")
        self.assertEqual(handheld["effective_dpi_min"], 300.0)

        banner = effective_dpi_check(9600, 4800, 96.0, 48.0, viewing_distance_ft=15.0)
        self.assertEqual(banner["recommended_min_dpi"], 100)
        self.assertEqual(banner["status"], "PASS")

    def test_cmyk_tac_and_body_text_knockout(self):
        over_ink = check_cmyk_tac(85, 80, 80, 90, substrate="uncoated_offset")
        self.assertEqual(over_ink["status"], "FAIL")
        self.assertEqual(over_ink["total_area_coverage_pct"], 335.0)

        rich_black_fill = check_cmyk_tac(60, 40, 40, 100, substrate="matte_satin_coated")
        self.assertEqual(rich_black_fill["status"], "PASS")

        small_text_4c = check_cmyk_tac(60, 40, 40, 100, substrate="matte_satin_coated", is_small_body_text=True)
        self.assertEqual(small_text_4c["status"], "FAIL")

    def test_perfect_bound_spine(self):
        spine = perfect_bound_spine_width(96, "100lb_gloss_text_148gsm")
        self.assertAlmostEqual(spine["spine_width_in"], 48 * 0.0046 + 0.030, places=4)

    def test_bopp_roll_estimate(self):
        roll = bopp_roll_label_estimate(2.25, gap_between_labels_in=0.125, labels_per_roll=1000, core_inner_diameter_in=3.0, unwind_direction=4)
        self.assertTrue(roll["fits_standard_8in_applicator_max_od"])
        self.assertEqual(roll["unwind_direction"], 4)


if __name__ == "__main__":
    unittest.main()
