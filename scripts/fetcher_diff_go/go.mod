module github.com/jmartinmatias/uncode.it/scripts/fetcher_diff_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/fetcher v0.0.0
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go v0.0.0
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/fetcher => ../../implementations/go/level-2/fetcher
	github.com/jmartinmatias/uncode.it/scripts/diff_clock_go => ../diff_clock_go
)
