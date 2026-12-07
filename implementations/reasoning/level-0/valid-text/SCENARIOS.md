# Valid Text — Scenarios

Behavioral scenarios that any application of valid text must satisfy.

---

## S1: Well formed is a yes or a no
The same input gets the same answer from anyone who asks.

## S2: The repair always passes the test
What comes out of mending is well formed.

## S3: Well-formed input is left alone
Mending it changes nothing, and mending twice is mending once.

## S4: Mending can merge
Two different broken inputs can mend to the same thing; where that matters, refuse instead.

## S5: The whole, not the pieces
Mending the parts one by one is not mending the whole.

## S6: Look all the way in
An input is well formed only when everything inside it is.

## S7: Too deep to check is a no
An input nested deeper than you are able to look is refused, never passed unread.
