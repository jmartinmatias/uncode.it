module github.com/jmartinmatias/uncode.it/scripts/auth_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system v0.0.0

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0 // indirect
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system => ../../implementations/go/level-4/auth-system
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../implementations/go/level-3/store
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../implementations/go/level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../implementations/go/level-3/state-machine
)
