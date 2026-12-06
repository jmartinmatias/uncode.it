"""Invented example. An internal KeyError is converted into the promised RouteNotFound."""


class RouteNotFound(LookupError):
    """No handler is registered for the requested path."""


class Resolver:
    """Resolves paths against a table of exact routes and aliases."""

    def __init__(self, routes: dict[str, str], aliases: dict[str, str] | None = None):
        self._routes = dict(routes)
        self._aliases = dict(aliases or {})

    def resolve(self, path: str) -> str:
        """Return the handler name for a path, following one alias.

        :param path: request path
        :returns: the handler name
        :raises RouteNotFound: if neither the path nor its alias is registered
        """
        key = self._aliases.get(path, path)
        try:
            return self._routes[key]
        except KeyError:
            raise RouteNotFound(path) from None
