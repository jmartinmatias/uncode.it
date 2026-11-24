module github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/router v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/router => ../../level-3/router
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware => ../../level-3/middleware
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor => ../../level-3/monitor
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../level-3/state-machine
)
