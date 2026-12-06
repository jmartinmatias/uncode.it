"""Invented example. The promised error depends on object state: the cursor must be exhausted."""


class TokenCursor:
    """Walks over a fixed list of tokens."""

    def __init__(self, tokens: list[str]) -> None:
        self._tokens = list(tokens)
        self._pos = 0

    def expect(self, kind: str) -> str:
        """Consume and return the next token, which must equal ``kind``.

        Raises
        ------
        EOFError
            If every token has already been consumed.
        SyntaxError
            If the next token is something other than ``kind``.
        """
        if self._pos >= len(self._tokens):
            raise EOFError(f"expected {kind!r} but input ended")
        token = self._tokens[self._pos]
        if token != kind:
            raise SyntaxError(f"expected {kind!r}, found {token!r}")
        self._pos += 1
        return token
