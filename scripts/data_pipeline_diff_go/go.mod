module github.com/jmartinmatias/uncode.it/scripts/data_pipeline_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../implementations/go/level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline => ../../implementations/go/level-4/data-pipeline
)
