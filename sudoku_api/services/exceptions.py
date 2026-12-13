class GameNotFoundError(Exception):
    """The user has no active game. Returned as 404."""


class InvalidCompletionError(Exception):
    """A submitted solution is incomplete or breaks the rules. Returned as 422."""
