"""Invented example. Evaluation errors are folded into an ``(ok, value)`` status tuple instead of being raised."""

import operator

_OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}


def evaluate(tokens, variables):
    """Evaluate a postfix expression such as ``["x", "2", "/"]``.

    Args:
        tokens: Postfix tokens: numbers, variable names, or operators.
        variables: Mapping of variable name to number.

    Returns:
        A pair ``(ok, value)`` with the numeric result.

    Raises:
        KeyError: If a token names a variable that is not defined.
        ZeroDivisionError: If the expression divides by zero.
    """
    stack = []
    try:
        for token in tokens:
            if token in _OPS:
                right = stack.pop()
                left = stack.pop()
                stack.append(_OPS[token](left, right))
            elif token.replace(".", "", 1).isdigit():
                stack.append(float(token))
            else:
                stack.append(variables[token])
    except (KeyError, ZeroDivisionError):
        return False, 0.0
    return True, stack[-1]
