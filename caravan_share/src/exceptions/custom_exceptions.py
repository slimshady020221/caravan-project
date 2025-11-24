# caravan_share/src/exceptions/custom_exceptions.py

class BusinessException(Exception):
    """Base class for custom business logic exceptions."""
    def __init__(self, message="A business rule was violated."):
        self.message = message
        super().__init__(self.message)

class InsufficientBalanceError(BusinessException):
    """Raised when a user's balance is insufficient for a transaction."""
    def __init__(self, message="Insufficient balance to complete the reservation."):
        super().__init__(message)

class DateConflictError(BusinessException):
    """Raised when a reservation's dates conflict with an existing one."""
    def __init__(self, message="The selected dates are not available for this caravan."):
        super().__init__(message)

class NotFoundError(BusinessException):
    """Raised when a requested entity (e.g., User, Caravan) is not found."""
    def __init__(self, entity_name: str, entity_id):
        message = f"{entity_name} with ID '{entity_id}' not found."
        super().__init__(message)
