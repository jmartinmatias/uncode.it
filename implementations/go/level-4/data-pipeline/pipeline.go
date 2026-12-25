// Package datapipeline provides an ETL engine with channels between stages,
// worker goroutines for parallel processing, configurable error policies,
// and deduplication. It composes L3 primitives: cache (deduplication).
//
// DEVIATION: Rather than importing L3 pipeline/queue/worker/monitor directly
// (whose typed generic APIs don't compose easily for an any-typed ETL flow),
// the data pipeline uses Go-native channels and goroutines to connect stages.
// This is more idiomatic for Go's concurrency model. The L3 cache is used
// directly for deduplication.
package datapipeline

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache"
)

// ErrorPolicy determines how failed records are handled.
type ErrorPolicy string

const (
	PolicyStop       ErrorPolicy = "stop"
	PolicySkip       ErrorPolicy = "skip"
	PolicyDeadLetter ErrorPolicy = "dead-letter"
)

// Record is a single data item flowing through the pipeline.
type Record struct {
	ID        string
	Data      any
	Metadata  map[string]any
	Timestamp time.Time
}

// StageFunc processes a record and returns the transformed record or error.
type StageFunc func(ctx context.Context, record Record) (Record, error)

// SourceFunc produces records. It sends them to the output channel and returns when done. It may
// close the channel itself, and need not. The context signals cancellation. A source that panics is
// reported as "stage:error" of the stage "source", like one that returns an error.
type SourceFunc func(ctx context.Context, out chan<- Record) error

// DestinationFunc consumes processed records.
type DestinationFunc func(ctx context.Context, record Record) error

// ErrDrop, returned by a stage, filters the record out: it goes no further and is not a failure
// (added 29 Nov 2026; until then a stage could not filter).
var ErrDrop = errors.New("record dropped by a stage")

// StageConfig configures a processing stage.
type StageConfig struct {
	Name    string
	Fn      StageFunc
	Workers int // concurrency for this stage (default 1)
}

// Option configures a DataPipeline.
type Option func(*DataPipeline)

// WithErrorPolicy sets the error handling policy.
func WithErrorPolicy(p ErrorPolicy) Option {
	return func(dp *DataPipeline) { dp.errorPolicy = p }
}

// WithBufferSize sets the channel buffer size between stages. Less than 0 is 0: no buffer.
func WithBufferSize(n int) Option {
	return func(dp *DataPipeline) { dp.bufferSize = max(n, 0) }
}

// WithDeduplication enables deduplication by record ID using L3 cache.
func WithDeduplication(enabled bool) Option {
	return func(dp *DataPipeline) { dp.dedup = enabled }
}

// WithDedupSize makes deduplication remember only the last n record IDs, for a pipeline that lives
// long and must not grow. A record seen longer ago is then processed again. 0 or less, the default,
// remembers all of them.
func WithDedupSize(n int) Option {
	return func(dp *DataPipeline) { dp.dedupSize = n }
}

// PipelineStatus holds runtime statistics.
type PipelineStatus struct {
	Running    bool
	Processed  int64
	Failed     int64
	Skipped    int64   // filtered out by a stage, or a duplicate
	Throughput float64 // records per second
}

// DataPipeline is an ETL engine with channels between stages.
type DataPipeline struct {
	mu          sync.RWMutex
	source      SourceFunc
	stages      []StageConfig
	destination DestinationFunc
	errorPolicy ErrorPolicy
	bufferSize  int
	dedup       bool
	dedupSize   int

	// L3 cache for deduplication
	dedupCache *cache.Cache[string, struct{}]

	// Runtime state
	running   bool
	processed int64
	failed    int64
	skipped   int64
	// stopped is set by the first failure under PolicyStop: nothing after it is looked at.
	stopped      atomic.Bool
	stopSource   context.CancelFunc
	startTime    time.Time
	deadLetterMu sync.Mutex
	deadLetters  []Record

	// A replay (set by Replay before the run starts, read by the run): the records at these
	// positions of the source's output are processed again, whatever deduplication has seen.
	replaying            bool
	replayFrom, replayTo int

	// Lifecycle
	ctx    context.Context
	cancel context.CancelFunc
	wg     sync.WaitGroup

	// Events
	eventMu        sync.RWMutex
	listeners      map[string][]dpListenerEntry
	nextListenerID int
}

type dpListenerEntry struct {
	id int
	fn func(any)
}

// New creates a DataPipeline.
func New(source SourceFunc, stages []StageConfig, dest DestinationFunc, opts ...Option) *DataPipeline {
	dp := &DataPipeline{
		source:      source,
		stages:      stages,
		destination: dest,
		errorPolicy: PolicySkip,
		bufferSize:  100,
		listeners:   make(map[string][]dpListenerEntry),
	}
	for _, o := range opts {
		o(dp)
	}

	// Until 25 Dec 2026 it remembered the last 100,000 records, each for an hour, and said so nowhere.
	// Beyond that a record went in twice.
	if dp.dedup {
		dp.dedupCache = cache.New(cache.Options[string, struct{}]{MaxSize: max(dp.dedupSize, 0)})
	}

	return dp
}

// Start begins pipeline processing.
func (dp *DataPipeline) Start(ctx context.Context) error {
	dp.mu.Lock()
	if dp.running {
		dp.mu.Unlock()
		return fmt.Errorf("pipeline already running")
	}
	dp.running = true
	dp.stopped.Store(false)
	dp.startTime = time.Now()
	dp.ctx, dp.cancel = context.WithCancel(ctx)
	dp.mu.Unlock()

	dp.wg.Add(1)
	go dp.run()

	return nil
}

// Replay runs the source again and processes the records at positions from (included) to to (not
// included) of its output, counted from 0, whether or not deduplication has seen them; they are
// remembered as seen. It returns when the run has ended. Added 30 Nov 2026: Go had no replay, and
// the spec's replay(from, to) was decided to mean positions in the source's output.
func (dp *DataPipeline) Replay(ctx context.Context, from, to int) error {
	if from < 0 || to < 0 {
		return fmt.Errorf("replay: a position is 0 or more")
	}
	dp.mu.Lock()
	if dp.running {
		dp.mu.Unlock()
		return fmt.Errorf("pipeline already running")
	}
	dp.replaying, dp.replayFrom, dp.replayTo = true, from, to
	dp.mu.Unlock()
	err := dp.Start(ctx)
	if err == nil {
		dp.wg.Wait()
	}
	dp.mu.Lock()
	dp.replaying = false
	dp.mu.Unlock()
	return err
}

// Stop gracefully stops the pipeline. It waits for the source to finish producing
// and all in-flight records to drain through stages. If the provided context
// expires, it force-cancels the pipeline. A run that has ended by itself is already stopped.
func (dp *DataPipeline) Stop(ctx context.Context) error {
	dp.mu.Lock()
	if !dp.running {
		dp.mu.Unlock()
		return nil
	}
	pipelineCancel := dp.cancel
	dp.mu.Unlock()

	done := make(chan struct{})
	go func() {
		dp.wg.Wait()
		close(done)
	}()

	select {
	case <-done:
		return nil
	case <-ctx.Done():
		pipelineCancel()
		<-done
		return ctx.Err()
	}
}

// Status returns current pipeline statistics.
func (dp *DataPipeline) Status() PipelineStatus {
	dp.mu.RLock()
	running := dp.running
	start := dp.startTime
	dp.mu.RUnlock()

	processed := atomic.LoadInt64(&dp.processed)
	failed := atomic.LoadInt64(&dp.failed)

	var throughput float64
	if running && !start.IsZero() {
		elapsed := time.Since(start).Seconds()
		if elapsed > 0 {
			throughput = float64(processed) / elapsed
		}
	}

	return PipelineStatus{
		Running:    running,
		Processed:  processed,
		Failed:     failed,
		Skipped:    atomic.LoadInt64(&dp.skipped),
		Throughput: throughput,
	}
}

// DeadLetters returns records that failed processing.
func (dp *DataPipeline) DeadLetters() []Record {
	dp.deadLetterMu.Lock()
	defer dp.deadLetterMu.Unlock()
	out := make([]Record, len(dp.deadLetters))
	copy(out, dp.deadLetters)
	return out
}

// On registers an event listener. Returns unsubscribe function.
// Events: "record:processed", "record:failed", "stage:error", "pipeline:complete", "throughput"
func (dp *DataPipeline) On(event string, fn func(any)) func() {
	dp.eventMu.Lock()
	id := dp.nextListenerID
	dp.nextListenerID++
	dp.listeners[event] = append(dp.listeners[event], dpListenerEntry{id: id, fn: fn})
	dp.eventMu.Unlock()
	return func() {
		dp.eventMu.Lock()
		defer dp.eventMu.Unlock()
		ls := dp.listeners[event]
		for i, entry := range ls {
			if entry.id == id {
				dp.listeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (dp *DataPipeline) emit(event string, data any) {
	dp.eventMu.RLock()
	entries := make([]dpListenerEntry, len(dp.listeners[event]))
	copy(entries, dp.listeners[event])
	dp.eventMu.RUnlock()
	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

// run carries every record from the source through the stages to the destination. Records are
// deduplicated once, as they enter (until 29 Nov 2026 every stage checked the same cache, so with
// two stages and deduplication on, the second stage dropped every record as a duplicate). Under
// PolicyStop each record goes through every stage and the destination before the next one is
// taken, so nothing after the first failure is looked at; until then later records were still
// loaded after a failed load. When the run ends, the pipeline is no longer running.
func (dp *DataPipeline) run() {
	defer dp.wg.Done()

	srcCtx, srcCancel := context.WithCancel(dp.ctx)
	defer srcCancel()
	dp.mu.Lock()
	dp.stopSource = srcCancel
	dp.mu.Unlock()

	sourceCh := make(chan Record, dp.bufferSize)
	dp.wg.Add(1)
	go func() {
		defer dp.wg.Done()
		defer closeOnce(sourceCh)
		if err := dp.extract(srcCtx, sourceCh); err != nil {
			if srcCtx.Err() == nil {
				dp.emit("stage:error", map[string]any{"stage": "source", "error": err})
			}
		}
	}()

	// The entry reads the source to its end even after a stop, so a source never blocks.
	entry := make(chan Record, dp.bufferSize)
	dp.wg.Add(1)
	go func() {
		defer dp.wg.Done()
		defer close(entry)
		position := 0 // of the next record in the source's output, from 0
		for record := range sourceCh {
			at := position
			position++
			if dp.replaying && (at < dp.replayFrom || at >= dp.replayTo) {
				continue
			}
			if dp.stopped.Load() {
				continue
			}
			// Under PolicyStop the sequential loop below deduplicates, so that nothing after the
			// first failure is counted.
			if dp.errorPolicy != PolicyStop && dp.duplicate(record) {
				continue
			}
			entry <- record
		}
	}()

	if dp.errorPolicy == PolicyStop {
		for record := range entry {
			if dp.stopped.Load() || dp.duplicate(record) {
				continue
			}
			dp.whole(record)
		}
	} else {
		var input <-chan Record = entry
		for _, stage := range dp.stages {
			output := make(chan Record, dp.bufferSize)
			dp.startStage(stage, input, output)
			input = output
		}
		for record := range input {
			dp.load(record)
		}
	}

	dp.mu.Lock()
	dp.running = false
	dp.mu.Unlock()
	dp.emit("pipeline:complete", dp.Status())
}

// duplicate tells whether a record already went in (and counts it as skipped), else marks it.
func (dp *DataPipeline) duplicate(record Record) bool {
	if !dp.dedup || dp.dedupCache == nil || record.ID == "" {
		return false
	}
	if !dp.replaying && dp.dedupCache.Has(record.ID) { // a replay reprocesses what was seen, and remembers it
		atomic.AddInt64(&dp.skipped, 1)
		return true
	}
	dp.dedupCache.Set(record.ID, struct{}{})
	return false
}

// whole takes one record through every stage and the destination.
func (dp *DataPipeline) whole(record Record) {
	for _, s := range dp.stages {
		next, err := dp.runStage(s, record)
		if errors.Is(err, ErrDrop) {
			atomic.AddInt64(&dp.skipped, 1)
			return
		}
		if err != nil {
			dp.handleError(s.Name, record, err)
			return
		}
		record = next
	}
	dp.load(record)
}

func (dp *DataPipeline) load(record Record) {
	if dp.stopped.Load() {
		return
	}
	if err := dp.deliver(record); err != nil {
		dp.handleError("destination", record, err)
		return
	}
	atomic.AddInt64(&dp.processed, 1)
	dp.emit("record:processed", record)
}

// Until 25 Dec 2026 a panic in the source or in the destination ended the whole program; only a
// stage's was caught. Now it is the source's or the destination's error.
func (dp *DataPipeline) extract(ctx context.Context, out chan<- Record) (e error) {
	defer func() {
		if rec := recover(); rec != nil {
			e = fmt.Errorf("source panic: %v", rec)
		}
	}()
	return dp.source(ctx, out)
}

func (dp *DataPipeline) deliver(record Record) (e error) {
	defer func() {
		if rec := recover(); rec != nil {
			e = fmt.Errorf("destination panic: %v", rec)
		}
	}()
	return dp.destination(dp.ctx, record)
}

// closeOnce closes the source's channel, unless the source did. Until 25 Dec 2026 SourceFunc told the
// source to close it, and a source that did so ended the whole program.
func closeOnce(ch chan Record) {
	defer func() { _ = recover() }()
	close(ch)
}

func (dp *DataPipeline) runStage(s StageConfig, record Record) (r Record, e error) {
	defer func() {
		if rec := recover(); rec != nil {
			e = fmt.Errorf("stage %q panic: %v", s.Name, rec)
		}
	}()
	return s.Fn(dp.ctx, record)
}

func (dp *DataPipeline) startStage(stage StageConfig, input <-chan Record, output chan<- Record) {
	workers := stage.Workers
	if workers <= 0 {
		workers = 1
	}

	var stageWg sync.WaitGroup
	for w := 0; w < workers; w++ {
		stageWg.Add(1)
		dp.wg.Add(1)
		go func(s StageConfig) {
			defer dp.wg.Done()
			defer stageWg.Done()
			for record := range input {
				result, err := dp.runStage(s, record)
				if errors.Is(err, ErrDrop) {
					atomic.AddInt64(&dp.skipped, 1)
					continue
				}
				if err != nil {
					dp.handleError(s.Name, record, err)
					continue
				}
				select {
				case output <- result:
				case <-dp.ctx.Done():
				}
			}
		}(stage)
	}

	dp.wg.Add(1)
	go func() {
		defer dp.wg.Done()
		stageWg.Wait()
		close(output)
	}()
}

// handleError counts a failure and applies the error policy.
func (dp *DataPipeline) handleError(stageName string, record Record, err error) {
	atomic.AddInt64(&dp.failed, 1)
	dp.emit("record:failed", map[string]any{"stage": stageName, "record": record, "error": err})
	dp.emit("stage:error", map[string]any{"stage": stageName, "error": err})

	switch dp.errorPolicy {
	case PolicyStop:
		dp.stopped.Store(true)
		dp.mu.RLock()
		stop := dp.stopSource
		dp.mu.RUnlock()
		if stop != nil {
			stop()
		}
	case PolicyDeadLetter:
		dp.deadLetterMu.Lock()
		dp.deadLetters = append(dp.deadLetters, record)
		dp.deadLetterMu.Unlock()
	}
}
