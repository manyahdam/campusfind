"""Business layer (Service Layer pattern, report Section 5.3).

Every business rule lives here exactly once, so the web routes, the
maintenance CLI and the tests all go through the same checks.
"""


class BusinessRuleError(Exception):
    """A business rule was broken. The message is safe to show to the user."""
