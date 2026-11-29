module github.com/jmartinmatias/uncode.it/scripts/signature_diff_go

go 1.22

require github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0

require github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0 // indirect

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../../implementations/go/level-0/hash

replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../../implementations/go/level-1/signature
