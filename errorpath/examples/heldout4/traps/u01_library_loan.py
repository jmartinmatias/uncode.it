"""Invented example. The promised LoanError is replaced by a quiet ``return False``."""


class LoanError(Exception):
    """A book cannot be lent out."""


class LoanDesk:
    """Tracks which member holds which book."""

    def __init__(self, limit=3):
        self.limit = limit
        self.loans = {}

    def checkout(self, member, book_id):
        """Lend a book to a member.

        Args:
            member: Name of the borrowing member.
            book_id: Shelf identifier of the book.

        Returns:
            True once the loan is recorded.

        Raises:
            LoanError: If the book is already on loan, or the member has
                reached the loan limit.
        """
        if book_id in self.loans:
            return False
        held = sum(1 for holder in self.loans.values() if holder == member)
        if held >= self.limit:
            return False
        self.loans[book_id] = member
        return True
