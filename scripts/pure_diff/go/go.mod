module github.com/jmartinmatias/uncode.it/scripts/pure_diff/go

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/and v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/apply v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/clone v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/compare v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/compose v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/constant v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/converge v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/curry v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/equals v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/flip v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/identity v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/istype v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/noop v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/not v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/nothing v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/or v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/pair v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/partial v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/fallback v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/filter v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/guard v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/if-then v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/join v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/loop v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/map v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/memo v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/merge v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/pipe v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/reduce v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/select v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/split v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/tap v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/try-catch v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/batch v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/iterator v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/lens v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/list v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/matcher v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/option v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/result v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/transformer v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/validator v0.0.0
)

replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/and => ../../../implementations/go/level-0/and
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/apply => ../../../implementations/go/level-0/apply
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/clone => ../../../implementations/go/level-0/clone
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/compare => ../../../implementations/go/level-0/compare
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/compose => ../../../implementations/go/level-0/compose
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/constant => ../../../implementations/go/level-0/constant
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/converge => ../../../implementations/go/level-0/converge
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/curry => ../../../implementations/go/level-0/curry
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/equals => ../../../implementations/go/level-0/equals
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/flip => ../../../implementations/go/level-0/flip
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/identity => ../../../implementations/go/level-0/identity
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/istype => ../../../implementations/go/level-0/is-type
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/noop => ../../../implementations/go/level-0/noop
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/not => ../../../implementations/go/level-0/not
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/nothing => ../../../implementations/go/level-0/nothing
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/or => ../../../implementations/go/level-0/or
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/pair => ../../../implementations/go/level-0/pair
replace github.com/jmartinmatias/uncode.it/implementations/go/level-0/partial => ../../../implementations/go/level-0/partial
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/fallback => ../../../implementations/go/level-1/fallback
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/filter => ../../../implementations/go/level-1/filter
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/guard => ../../../implementations/go/level-1/guard
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/if-then => ../../../implementations/go/level-1/if-then
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/join => ../../../implementations/go/level-1/join
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/loop => ../../../implementations/go/level-1/loop
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/map => ../../../implementations/go/level-1/map
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/memo => ../../../implementations/go/level-1/memo
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/merge => ../../../implementations/go/level-1/merge
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/pipe => ../../../implementations/go/level-1/pipe
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/reduce => ../../../implementations/go/level-1/reduce
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/select => ../../../implementations/go/level-1/select
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/split => ../../../implementations/go/level-1/split
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/tap => ../../../implementations/go/level-1/tap
replace github.com/jmartinmatias/uncode.it/implementations/go/level-1/try-catch => ../../../implementations/go/level-1/try-catch
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/batch => ../../../implementations/go/level-2/batch
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/iterator => ../../../implementations/go/level-2/iterator
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/lens => ../../../implementations/go/level-2/lens
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/list => ../../../implementations/go/level-2/list
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/matcher => ../../../implementations/go/level-2/matcher
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/option => ../../../implementations/go/level-2/option
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/result => ../../../implementations/go/level-2/result
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/transformer => ../../../implementations/go/level-2/transformer
replace github.com/jmartinmatias/uncode.it/implementations/go/level-2/validator => ../../../implementations/go/level-2/validator
