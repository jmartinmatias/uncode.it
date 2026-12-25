module github.com/jmartinmatias/uncode.it/scripts/scheduler_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/scheduler v0.0.0
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/scheduler => ../../implementations/go/level-2/scheduler
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go => ../diff_clock_go
)
