module github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0
)

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0 // indirect
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record v0.0.0 // indirect
)

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../level-0/hash

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../../level-1/chain

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../../level-1/signature

replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => ../../level-2/record

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => ../../level-3/gate

replace github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => ../../level-4/keeper

replace github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../../level-3/state-machine

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => ../../level-0/valid-text
