module github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../level-3/state-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../level-3/store
)
