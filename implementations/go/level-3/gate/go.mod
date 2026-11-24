module github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record v0.0.0
)

require github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../level-0/hash

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../../level-1/chain

replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => ../../level-2/record

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../../level-1/signature
