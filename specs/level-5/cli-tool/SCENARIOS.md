# SCENARIOS: cli-tool
# ⚠️ HOLDOUT

## S1: Basic command
- cli.run(["greet", "JL"]) → ok("Hello JL")

## S2: Options
- cli.run(["greet", "--loud", "JL"]) → ok("HELLO JL")

## S3: Unknown command
- cli.run(["nonexistent"]) → error with usage help; exit code 2

## S4: Help
- cli.run(["--help"]) → prints command list and usage

## S5: Version
- cli.run(["--version"]) → prints version string

## S6: Nested commands
- cli.run(["users", "list", "--active"]) → ok(activeUserList)

## S7: Global middleware
- cli.run(["--verbose", "greet", "JL"]) → verbose logging enabled for command

## S8: Stdin pipe
- echo "data" | cli.run(["process"]) → processes piped data

## S9: JSON output format
- cli.run(["list", "--format", "json"]) → valid JSON output

## S10: Error handling
- cli.run(["fail"]) → error with message; exit code 1

## S11: Config file
- ~/.toolrc contains { defaultFormat: "json" }; cli.run(["list"]) → JSON output without explicit flag

## S12: No new primitives
- Every feature (arg parsing, routing, execution, output) composed from Level 0-4 locked primitives
