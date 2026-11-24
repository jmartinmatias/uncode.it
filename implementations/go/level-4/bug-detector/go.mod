module github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor => ../../level-3/monitor
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../level-3/state-machine
)
