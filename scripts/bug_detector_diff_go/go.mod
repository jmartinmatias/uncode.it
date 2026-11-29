module github.com/jmartinmatias/uncode.it/scripts/bug_detector_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../implementations/go/level-3/state-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector => ../../implementations/go/level-4/bug-detector
)
