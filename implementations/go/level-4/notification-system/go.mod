module github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../level-3/store
)
