module github.com/jmartinmatias/uncode.it/scripts/event_bus_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/event-bus v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/event-bus => ../../implementations/go/level-4/event-bus
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../implementations/go/level-3/store
)
