"""
Deterministic Validation Tools for Phoenix Resorts Reservation Chatbot
Course: DLMAIPAIUC01 - Project: AI Use Case
Student: Himanshu Saxena (Matr. No.: 9219463)

These deterministic Python functions handle strict business logic rules, 
date arithmetic, boundary constraints, and price calculations to ensure 0% hallucination.
"""

import datetime

ROOM_RATES = {
    "Standard King": 120.0,
    "Deluxe King Room": 150.0,
    "Executive Suite": 250.0,
    "Family Suite": 300.0
}

BREAKFAST_PER_GUEST_PER_DAY = 20.0


def validate_booking_dates(check_in_date: str, check_out_date: str) -> dict:
    """
    Validates check-in and check-out dates for hotel reservations.
    
    Args:
        check_in_date: Check-in date in YYYY-MM-DD format (e.g. '2026-12-01').
        check_out_date: Check-out date in YYYY-MM-DD format (e.g. '2026-12-05').
        
    Returns:
        dict: Validation result with status, stay_duration_nights, or error message.
    """
    try:
        check_in = datetime.datetime.strptime(check_in_date.strip(), "%Y-%m-%d").date()
        check_out = datetime.datetime.strptime(check_out_date.strip(), "%Y-%m-%d").date()
    except ValueError:
        return {
            "is_valid": False,
            "status": "INVALID_FORMAT",
            "message": "Dates must be provided in YYYY-MM-DD format (e.g., '2026-12-01')."
        }
    # Past date check: check-in cannot be in the past
    today = datetime.date.today()
    if check_in < today:
        return {
            "is_valid": False,
            "status": "PAST_CHECK_IN_DATE",
            "message": (
                f"Check-in date ({check_in_date}) is in the past. "
                f"Please choose a check-in date on or after today ({today.isoformat()})."
            )
        }
    # Temporal logic check: check-out must be strictly after check-in
    if check_out <= check_in:
        return {
            "is_valid": False,
            "status": "CHECK_OUT_BEFORE_CHECK_IN",
            "message": f"Check-out date ({check_out_date}) must be at least one day after check-in date ({check_in_date})."
        }

    nights = (check_out - check_in).days
    
    # Maximum stay restriction (30 nights)
    if nights > 30:
        return {
            "is_valid": False,
            "status": "EXCEEDS_MAX_STAY",
            "message": "Online reservations are limited to a maximum stay of 30 consecutive nights."
        }

    return {
        "is_valid": True,
        "status": "VALID",
        "check_in": check_in_date,
        "check_out": check_out_date,
        "stay_duration_nights": nights,
        "message": f"Valid stay duration of {nights} night(s)."
    }


def validate_guest_count(guest_count: int) -> dict:
    """
    Validates the number of guests for a booking request.
    
    Args:
        guest_count: Number of guests requesting room reservation.
        
    Returns:
        dict: Validation status and recommended room configuration.
    """
    if not isinstance(guest_count, int) or guest_count < 1:
        return {
            "is_valid": False,
            "status": "INVALID_GUEST_COUNT",
            "message": "Guest count must be a positive integer of at least 1 guest."
        }

    if guest_count > 10:
        return {
            "is_valid": False,
            "status": "EXCEEDS_MAX_GUESTS",
            "message": "Maximum online capacity is 10 guests. For group bookings (>10 guests), please contact events@phoenixresorts.com."
        }

    # Room recommendation logic
    recommended_rooms = 1 if guest_count <= 4 else (guest_count + 3) // 4

    return {
        "is_valid": True,
        "status": "VALID",
        "guest_count": guest_count,
        "recommended_rooms": recommended_rooms,
        "message": f"Valid guest count of {guest_count} guest(s) ({recommended_rooms} room(s) recommended)."
    }


def calculate_booking_summary(
    guest_name: str,
    check_in_date: str,
    check_out_date: str,
    guest_count: int,
    room_type: str = "Deluxe King Room",
    breakfast_included: bool = False,
    payment_preference: str = "Pay at Hotel"
) -> dict:
    """
    Generates a final, deterministic booking calculation and summary payload.
    
    Args:
        guest_name: Full name of the primary guest.
        check_in_date: Validated check-in date (YYYY-MM-DD).
        check_out_date: Validated check-out date (YYYY-MM-DD).
        guest_count: Validated number of guests.
        room_type: Selected room category ('Standard King', 'Deluxe King Room', 'Executive Suite', or 'Family Suite').
        breakfast_included: Whether daily breakfast option is selected.
        payment_preference: Payment method (e.g. 'Pay at Hotel', 'Credit Card', 'Debit Card').
        
    Returns:
        dict: Complete booking confirmation payload with breakdown of charges.
    """
    date_val = validate_booking_dates(check_in_date, check_out_date)
    if not date_val["is_valid"]:
        return {"success": False, "error": date_val["message"]}

    guest_val = validate_guest_count(guest_count)
    if not guest_val["is_valid"]:
        return {"success": False, "error": guest_val["message"]}

    nights = date_val["stay_duration_nights"]
    base_rate = ROOM_RATES.get(room_type, 150.0)
    
    room_cost = base_rate * nights
    breakfast_cost = (BREAKFAST_PER_GUEST_PER_DAY * guest_count * nights) if breakfast_included else 0.0
    total_cost = room_cost + breakfast_cost

    # Deterministic reference ID generation
    hash_seed = abs(hash(f"{guest_name}{check_in_date}{check_out_date}{guest_count}")) % 90000 + 10000
    booking_reference = f"PR-{hash_seed}"

    return {
        "success": True,
        "booking_reference": booking_reference,
        "guest_name": guest_name.strip().title(),
        "hotel_name": "Phoenix Resorts",
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "stay_duration_nights": nights,
        "guest_count": guest_count,
        "room_type": room_type,
        "breakfast_included": breakfast_included,
        "payment_preference": payment_preference,
        "price_breakdown": {
            "nightly_rate": f"${base_rate:.2f}",
            "room_total": f"${room_cost:.2f}",
            "breakfast_total": f"${breakfast_cost:.2f}",
            "total_estimated_cost": f"${total_cost:.2f}"
        },
        "confirmation_message": (
            f"Reservation {booking_reference} confirmed at Phoenix Resorts for {guest_name.title()}! "
            f"{room_type} for {nights} night(s) ({check_in_date} to {check_out_date}), {guest_count} guest(s), "
            f"breakfast {'included' if breakfast_included else 'not included'}. "
            f"Total estimated charge: ${total_cost:.2f} ({payment_preference})."
        )
    }
