module github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../level-3/cache
)
