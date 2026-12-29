"""
Unit Tests for Phoenix Resorts Deterministic Validation Tools
Course: DLMAIPAIUC01 - Project: AI Use Case
Student: Himanshu Saxena (Matr. No.: 9219463)

Run with:
  python test_chatbot.py
"""

import unittest
from tools import (
    validate_booking_dates,
    validate_guest_count,
    calculate_booking_summary
)

class TestHotelChatbotTools(unittest.TestCase):

    def test_valid_booking_dates(self):
        result = validate_booking_dates("2026-12-01", "2026-12-05")
        self.assertTrue(result["is_valid"])
        self.assertEqual(result["status"], "VALID")
        self.assertEqual(result["stay_duration_nights"], 4)

    def test_invalid_check_out_before_check_in(self):
        result = validate_booking_dates("2026-12-10", "2026-12-05")
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "CHECK_OUT_BEFORE_CHECK_IN")

    def test_invalid_same_day_check_out(self):
        result = validate_booking_dates("2026-12-01", "2026-12-01")
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "CHECK_OUT_BEFORE_CHECK_IN")

    def test_invalid_date_format(self):
        result = validate_booking_dates("01/12/2026", "05/12/2026")
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "INVALID_FORMAT")

    def test_valid_guest_count(self):
        result = validate_guest_count(2)
        self.assertTrue(result["is_valid"])
        self.assertEqual(result["guest_count"], 2)
        self.assertEqual(result["recommended_rooms"], 1)

    def test_exceeds_max_guests(self):
        result = validate_guest_count(15)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "EXCEEDS_MAX_GUESTS")

    def test_invalid_negative_guests(self):
        result = validate_guest_count(0)
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["status"], "INVALID_GUEST_COUNT")

    def test_calculate_booking_summary(self):
        summary = calculate_booking_summary(
            guest_name="John Doe",
            check_in_date="2026-12-01",
            check_out_date="2026-12-05",
            guest_count=2,
            room_type="Deluxe King Room",
            breakfast_included=True,
            payment_preference="Pay at Hotel"
        )
        self.assertTrue(summary["success"])
        self.assertEqual(summary["hotel_name"], "Phoenix Resorts")
        self.assertEqual(summary["stay_duration_nights"], 4)
        self.assertEqual(summary["price_breakdown"]["total_estimated_cost"], "$760.00")
        self.assertTrue(summary["booking_reference"].startswith("PR-"))

if __name__ == "__main__":
    unittest.main()
