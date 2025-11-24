# caravan_share/tests/test_booking_service.py

import unittest
from datetime import date
from decimal import Decimal

# Adjust imports to be relative to the project root
# This assumes you run tests from the project root directory.
from caravan_share.src.models.domain import User, Caravan, Reservation
from caravan_share.src.repositories.memory_repository import (
    MemoryUserRepo,
    MemoryCaravanRepo,
    MemoryReservationRepo,
)
from caravan_share.src.services.booking_service import BookingService
from caravan_share.src.exceptions.custom_exceptions import (
    InsufficientBalanceError,
    DateConflictError,
    NotFoundError,
)

class TestBookingService(unittest.TestCase):
    """Test suite for the BookingService."""

    def setUp(self):
        """
        2. Set up initial data and repositories for each test.
        This method is run before each test function.
        """
        # Create some fake users and caravans
        self.user_with_balance = User(id=1, name="Alice", email="a@test.com", password="pw", balance=Decimal("1000.00"))
        self.user_without_balance = User(id=2, name="Bob", email="b@test.com", password="pw", balance=Decimal("100.00"))
        self.caravan1 = Caravan(id=101, host_id=1, name="Cozy Camper", location="Cali", price_per_day=Decimal("100.00"), max_people=4, status="available")
        
        # Initialize repositories with the fake data
        self.user_repo = MemoryUserRepo({
            self.user_with_balance.id: self.user_with_balance,
            self.user_without_balance.id: self.user_without_balance,
        })
        self.caravan_repo = MemoryCaravanRepo({
            self.caravan1.id: self.caravan1
        })
        self.reservation_repo = MemoryReservationRepo() # Starts empty for each test

        # Instantiate the service with the mock repositories
        self.booking_service = BookingService(
            user_repo=self.user_repo,
            caravan_repo=self.caravan_repo,
            reservation_repo=self.reservation_repo,
        )

    def test_create_reservation_success(self):
        """
        3. Test Case 1: A successful reservation should decrease user balance
           and create a reservation object.
        """
        start = date(2025, 7, 10)
        end = date(2025, 7, 15)
        num_days = (end - start).days
        expected_price = self.caravan1.price_per_day * num_days
        initial_balance = self.user_with_balance.balance

        # Action
        created_reservation = self.booking_service.create_reservation(
            user_id=self.user_with_balance.id,
            caravan_id=self.caravan1.id,
            start_date=start,
            end_date=end,
        )

        # Assertions
        # Check the returned object
        self.assertIsNotNone(created_reservation)
        self.assertEqual(created_reservation.user_id, self.user_with_balance.id)
        self.assertEqual(created_reservation.caravan_id, self.caravan1.id)
        self.assertEqual(created_reservation.total_price, expected_price)
        self.assertEqual(created_reservation.status, "confirmed")

        # Check if user balance was correctly deducted
        updated_user = self.user_repo.get(self.user_with_balance.id)
        self.assertEqual(updated_user.balance, initial_balance - expected_price)
        
        # Check if the reservation was actually saved
        saved_reservation = self.reservation_repo.get(created_reservation.id)
        self.assertEqual(saved_reservation, created_reservation)

    def test_create_reservation_insufficient_balance(self):
        """
        4. Test Case 2: Should raise InsufficientBalanceError if balance is too low.
        """
        start = date(2025, 8, 1)
        end = date(2025, 8, 5) # 4 days * 100/day = 400. User has 100.

        # Use assertRaises as a context manager to check for the exception
        with self.assertRaises(InsufficientBalanceError) as context:
            self.booking_service.create_reservation(
                user_id=self.user_without_balance.id,
                caravan_id=self.caravan1.id,
                start_date=start,
                end_date=end,
            )
        
        # Optional: Check the exception message
        self.assertIn("User balance", str(context.exception))
        
        # Verify balance hasn't changed
        user = self.user_repo.get(self.user_without_balance.id)
        self.assertEqual(user.balance, Decimal("100.00"))


    def test_create_reservation_date_conflict(self):
        """
        5. Test Case 3: Should raise DateConflictError for overlapping dates.
        """
        # First, create an initial booking
        self.booking_service.create_reservation(
            user_id=self.user_with_balance.id,
            caravan_id=self.caravan1.id,
            start_date=date(2025, 9, 1),
            end_date=date(2025, 9, 10),
        )

        # Now, attempt to book an overlapping period
        with self.assertRaises(DateConflictError) as context:
            self.booking_service.create_reservation(
                user_id=self.user_with_balance.id,
                caravan_id=self.caravan1.id,
                start_date=date(2025, 9, 5), # Overlaps with 9/1 - 9/10
                end_date=date(2025, 9, 15),
            )
            
        self.assertIn("dates are not available", str(context.exception))

    def test_create_reservation_not_found(self):
        """
        6. Test Case 4: Should raise NotFoundError for non-existent entities.
        """
        start = date(2025, 10, 1)
        end = date(2025, 10, 5)
        
        # Test with a non-existent user
        with self.assertRaises(NotFoundError) as context:
            self.booking_service.create_reservation(
                user_id=999, # Non-existent user ID
                caravan_id=self.caravan1.id,
                start_date=start,
                end_date=end,
            )
        self.assertIn("User with ID '999' not found", str(context.exception))
        
        # Test with a non-existent caravan
        with self.assertRaises(NotFoundError) as context:
            self.booking_service.create_reservation(
                user_id=self.user_with_balance.id,
                caravan_id=999, # Non-existent caravan ID
                start_date=start,
                end_date=end,
            )
        self.assertIn("Caravan with ID '999' not found", str(context.exception))

# This allows running the tests directly from the command line
if __name__ == '__main__':
    unittest.main()
