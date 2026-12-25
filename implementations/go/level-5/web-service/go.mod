module github.com/jmartinmatias/uncode.it/implementations/go/level-5/web-service

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system v0.0.0

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0 // indirect
)

replace github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system => ../../level-4/auth-system

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../level-3/cache

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../level-3/state-machine

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../level-3/store
