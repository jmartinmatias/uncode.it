module github.com/jmartinmatias/uncode.it/scripts/race_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/race v0.0.0
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/race => ../../implementations/go/level-1/race
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go => ../diff_clock_go
)
