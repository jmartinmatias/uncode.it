module example.com/first-payment

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox v0.0.0
)

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate v0.0.0 // indirect
)

// Every brick that is used, and every brick those are built on.
replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../../implementations/go/level-0/hash
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => ../../../implementations/go/level-0/valid-text
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../../../implementations/go/level-1/chain
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../../../implementations/go/level-1/signature
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => ../../../implementations/go/level-2/record
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => ../../../implementations/go/level-3/gate
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => ../../../implementations/go/level-4/keeper
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox => ../../../implementations/go/level-5/toolbox
)
