module github.com/jmartinmatias/uncode.it/scripts/pool_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/pool v0.0.0
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/pool => ../../implementations/go/level-2/pool
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go => ../diff_clock_go
)
