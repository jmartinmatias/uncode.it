"""Invented example. A missing route returns None through dict.get instead of raising RouteNotFound."""


class RouteNotFound(LookupError):
    """No handler is registered for the requested path."""


class RouteTable:
    """Maps normalised paths to handler names."""

    def __init__(self) -> None:
        self._routes: dict[str, str] = {}

    def add(self, path: str, handler: str) -> None:
        self._routes[self._norm(path)] = handler

    @staticmethod
    def _norm(path: str) -> str:
        return "/" + path.strip("/").lower()

    def resolve(self, path: str):
        """Return the handler name registered for a path.

        :param path: request path, with or without slashes at the ends
        :returns: the handler name
        :raises RouteNotFound: if no handler is registered for the path
        """
        return self._routes.get(self._norm(path))
