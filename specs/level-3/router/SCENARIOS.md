# SCENARIOS: router
# ⚠️ HOLDOUT

## S1: Exact match
- const r = router().route("/hello", () => "world").build(); (await r.handle("/hello")).getOrElse("") → "world"

## S2: No match, no fallback — error
- (await r.handle("/other")).isError() → true

## S3: Fallback
- const r = router().route("/hello", () => "world").fallback(() => "404").build(); (await r.handle("/other")).getOrElse("") → "404"

## S4: Path params
- const r = router().route("/users/:id", (input, { id }) => `user-${id}`).build(); (await r.handle("/users/42")).getOrElse("") → "user-42"

## S5: Multiple params
- const r = router().route("/users/:userId/posts/:postId", (_, p) => p).build(); const result = (await r.handle("/users/1/posts/99")).getOrElse({}); result.userId → "1"; result.postId → "99"

## S6: First match wins
- const r = router().route("/test", () => "first").route("/test", () => "second").build(); (await r.handle("/test")).getOrElse("") → "first"

## S7: Predicate pattern
- const r = router().route(x => x.startsWith("/api"), () => "api").route(x => true, () => "other").build(); (await r.handle("/api/test")).getOrElse("") → "api"

## S8: Regex pattern
- const r = router().route(/^\/files\/(.+)$/, (input, params) => params[0]).build(); (await r.handle("/files/doc.pdf")).getOrElse("") → "doc.pdf"

## S9: Nested router
- const sub = router().route("/list", () => "users list").build(); const r = router().route("/users/*", sub).build(); (await r.handle("/users/list")).getOrElse("") → "users list"

## S10: Handler receives full input
- const r = router().route("/echo", input => input).build(); (await r.handle("/echo")).getOrElse("") → "/echo"

## S11: match without executing
- const r = router().route("/users/:id", () => {}).build(); const m = r.match("/users/42"); m.isOk() → true; m.getOrElse({}).params.id → "42"
