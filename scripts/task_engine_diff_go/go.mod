module github.com/jmartinmatias/uncode.it/scripts/task_engine_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine => ../../implementations/go/level-4/task-engine
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../implementations/go/level-3/state-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../implementations/go/level-3/store
)
