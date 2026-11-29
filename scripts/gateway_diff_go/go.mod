module github.com/jmartinmatias/uncode.it/scripts/gateway_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway v0.0.0

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0 // indirect
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../implementations/go/level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware => ../../implementations/go/level-3/middleware
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor => ../../implementations/go/level-3/monitor
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/router => ../../implementations/go/level-3/router
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../implementations/go/level-3/state-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway => ../../implementations/go/level-4/api-gateway
)
