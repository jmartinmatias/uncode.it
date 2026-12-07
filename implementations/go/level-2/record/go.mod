module github.com/jmartinmatias/uncode.it/implementations/go/level-2/record

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0
)

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../level-0/hash

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../../level-1/chain

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => ../../level-0/valid-text
