module github.com/jmartinmatias/uncode.it/scripts/defer_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/defer v0.0.0
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/defer => ../../implementations/go/level-1/defer
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go => ../diff_clock_go
)
