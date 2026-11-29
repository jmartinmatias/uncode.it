module github.com/jmartinmatias/uncode.it/scripts/notification_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0 // indirect

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../../implementations/go/level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../../implementations/go/level-3/store
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system => ../../implementations/go/level-4/notification-system
)
