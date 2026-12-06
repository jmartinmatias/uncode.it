"""Invented example. StopIteration is caught inside and turned into the promised error."""


def read_group(tokens):
    """Collect the tokens between an opening "(" and its matching ")".

    The first token must be "(". Nested groups are kept flat in the result.

    Raises ValueError if the token stream ends before the group is closed,
    or if it does not start with "(".
    """
    stream = iter(tokens)
    if next(stream, None) != "(":
        raise ValueError("group must start with '('")
    depth, inside = 1, []
    while True:
        try:
            token = next(stream)
        except StopIteration:
            raise ValueError(f"unclosed group at depth {depth}") from None
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
            if depth == 0:
                return inside
        inside.append(token)
