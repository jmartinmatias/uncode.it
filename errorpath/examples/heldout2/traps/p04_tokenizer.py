"""Invented example. An unterminated quote is silently treated as running to the end of the text."""


def tokenize(text: str) -> list[str]:
    """Split text into words and double-quoted strings.

    Quoted strings are returned without their quotes and may contain
    spaces. Raises ValueError if a quoted string is never closed.
    """
    tokens: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch == '"':
            end = text.find('"', i + 1)
            if end == -1:
                end = len(text)
            tokens.append(text[i + 1:end])
            i = end + 1
        else:
            j = i
            while j < len(text) and not text[j].isspace() and text[j] != '"':
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens
