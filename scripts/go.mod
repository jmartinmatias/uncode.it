module github.com/jmartinmatias/uncode.it/scripts

go 1.22

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/empathy v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/mirror v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/narrative v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/api-client v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/pipeline v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/queue v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/router v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/worker v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/event-bus v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/agent v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/cli-tool v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/web-service v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/council v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/evolver v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/factory v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/federation v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/genesis v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/registry v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/discoverer v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/governor v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/observer v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/philosopher v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/synthesizer v0.0.0
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/transcender v0.0.0
)

require (
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker v0.0.0 // indirect
)

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => ../implementations/go/level-0/hash
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => ../implementations/go/level-0/valid-text
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => ../implementations/go/level-1/chain
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry => ../implementations/go/level-1/retry
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => ../implementations/go/level-1/signature
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/empathy => ../implementations/go/level-10/empathy
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/mirror => ../implementations/go/level-10/mirror
	github.com/jmartinmatias/uncode.it/implementations/go/level-10/narrative => ../implementations/go/level-10/narrative
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker => ../implementations/go/level-2/circuit-breaker
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => ../implementations/go/level-2/record
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/result => ../implementations/go/level-2/result
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/api-client => ../implementations/go/level-3/api-client
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache => ../implementations/go/level-3/cache
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => ../implementations/go/level-3/gate
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware => ../implementations/go/level-3/middleware
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor => ../implementations/go/level-3/monitor
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/pipeline => ../implementations/go/level-3/pipeline
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/queue => ../implementations/go/level-3/queue
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/router => ../implementations/go/level-3/router
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine => ../implementations/go/level-3/state-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/store => ../implementations/go/level-3/store
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/worker => ../implementations/go/level-3/worker
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway => ../implementations/go/level-4/api-gateway
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system => ../implementations/go/level-4/auth-system
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector => ../implementations/go/level-4/bug-detector
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline => ../implementations/go/level-4/data-pipeline
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/event-bus => ../implementations/go/level-4/event-bus
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => ../implementations/go/level-4/keeper
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system => ../implementations/go/level-4/notification-system
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine => ../implementations/go/level-4/task-engine
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/agent => ../implementations/go/level-5/agent
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/cli-tool => ../implementations/go/level-5/cli-tool
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine => ../implementations/go/level-5/kept-machine
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox => ../implementations/go/level-5/toolbox
	github.com/jmartinmatias/uncode.it/implementations/go/level-5/web-service => ../implementations/go/level-5/web-service
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/council => ../implementations/go/level-6/council
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/evolver => ../implementations/go/level-6/evolver
	github.com/jmartinmatias/uncode.it/implementations/go/level-6/factory => ../implementations/go/level-6/factory
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/federation => ../implementations/go/level-7/federation
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/genesis => ../implementations/go/level-7/genesis
	github.com/jmartinmatias/uncode.it/implementations/go/level-7/registry => ../implementations/go/level-7/registry
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/discoverer => ../implementations/go/level-8/discoverer
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/governor => ../implementations/go/level-8/governor
	github.com/jmartinmatias/uncode.it/implementations/go/level-8/observer => ../implementations/go/level-8/observer
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/philosopher => ../implementations/go/level-9/philosopher
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/synthesizer => ../implementations/go/level-9/synthesizer
	github.com/jmartinmatias/uncode.it/implementations/go/level-9/transcender => ../implementations/go/level-9/transcender
)
