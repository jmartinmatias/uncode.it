module github.com/jmartinmatias/uncode.it/scripts/api_client_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/api-client v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/api-client => ../../implementations/go/level-3/api-client
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker => ../../implementations/go/level-2/circuit-breaker
)
