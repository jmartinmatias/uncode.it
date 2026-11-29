module github.com/jmartinmatias/uncode.it/scripts/pipeline_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/pipeline v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/pipeline => ../../implementations/go/level-3/pipeline
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry => ../../implementations/go/level-1/retry
)
