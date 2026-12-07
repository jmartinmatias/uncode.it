module github.com/jmartinmatias/uncode.it/scripts/rolled_cross_go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox v0.0.0
)

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record v0.0.0 // indirect
)

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../implementations/go/level-0/hash

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../../implementations/go/level-1/chain

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../../implementations/go/level-1/signature

replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => ../../implementations/go/level-2/record

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => ../../implementations/go/level-3/gate

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../implementations/go/level-3/state-machine

replace github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => ../../implementations/go/level-4/keeper

replace github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine => ../../implementations/go/level-5/kept-machine

replace github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox => ../../implementations/go/level-5/toolbox

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => ../../implementations/go/level-0/valid-text
