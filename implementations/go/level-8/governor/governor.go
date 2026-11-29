// Package governor provides meta-governance — the Level 8 intelligence
// primitive that enforces policies across ecosystems, manages lifecycle
// rules (deprecation, promotion, quarantine), arbitrates conflicts between
// competing primitives, and maintains ecosystem health.
//
// Composes from:
//   - L7 federation patterns (cross-ecosystem coordination)
//   - L7 registry patterns (catalog governance)
//   - L5 agent patterns (policy enforcement intelligence)
//   - L4 event-bus patterns (governance event streaming)
//   - L3 validator patterns (rule checking)
package governor

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Primitive describes a primitive subject to governance.
type Primitive struct {
	Name       string  `json:"name"`
	Level      int     `json:"level"`
	Lang       string  `json:"lang"`
	Score      float64 `json:"score"`
	UsageCount int     `json:"usage_count"`
	Ecosystem  string  `json:"ecosystem"`
	Deprecated bool    `json:"deprecated"`
	// ComposesFrom lists what the primitive is built from (added 29 Nov 2026, for cascades).
	ComposesFrom []string `json:"composes_from,omitempty"`
}

// PolicyKind is a typed constant for policy types.
type PolicyKind string

const (
	PolicyMinScore     PolicyKind = "min_score"
	PolicyMinUsage     PolicyKind = "min_usage"
	PolicyMaxLevel     PolicyKind = "max_level"
	PolicyRequireTag   PolicyKind = "require_tag"
	PolicyDeprecateOld PolicyKind = "deprecate_old"
)

// Policy is a governance rule applied across ecosystems.
type Policy struct {
	Name        string     `json:"name"`
	Kind        PolicyKind `json:"kind"`
	Threshold   float64    `json:"threshold,omitempty"`
	StringValue string     `json:"string_value,omitempty"`
	Enabled     bool       `json:"enabled"`
}

// Violation represents a policy violation.
type Violation struct {
	Policy    string  `json:"policy"`
	Primitive string  `json:"primitive"`
	Ecosystem string  `json:"ecosystem"`
	Reason    string  `json:"reason"`
	Severity  float64 `json:"severity"`
}

// Action is a governance action to take.
type ActionKind string

const (
	ActionDeprecate  ActionKind = "deprecate"
	ActionPromote    ActionKind = "promote"
	ActionQuarantine ActionKind = "quarantine"
	ActionApprove    ActionKind = "approve"
)

// Action describes a governance decision.
type Action struct {
	Kind      ActionKind `json:"kind"`
	Primitive string     `json:"primitive"`
	Ecosystem string     `json:"ecosystem"`
	Reason    string     `json:"reason"`
	Time      time.Time  `json:"time"`
}

// AuditResult captures a full governance audit.
type AuditResult struct {
	Violations []Violation `json:"violations"`
	Actions    []Action    `json:"actions"`
	Compliant  int         `json:"compliant"`
	Total      int         `json:"total"`
	AuditedAt  time.Time   `json:"audited_at"`
}

// Ecosystem is an interface for governable primitive sources.
type Ecosystem interface {
	Primitives(ctx context.Context) ([]Primitive, error)
	Name() string
}

// Status reports governor state.
type Status struct {
	Ecosystems      int `json:"ecosystems"`
	Policies        int `json:"policies"`
	TotalAudits     int `json:"total_audits"`
	TotalViolations int `json:"total_violations"`
	TotalActions    int `json:"total_actions"`
}

// Event represents a governor lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Governor.
type Option func(*Governor)

// WithAutoEnforce enables automatic action generation for violations.
func WithAutoEnforce(enabled bool) Option {
	return func(g *Governor) {
		g.autoEnforce = enabled
	}
}

// WithCascadeDepth sets how many steps deep a change is followed by Cascade (default 3).
func WithCascadeDepth(n int) Option {
	return func(g *Governor) {
		if n >= 0 {
			g.cascade = n
		}
	}
}

// WithMaxActions caps the actions per audit.
func WithMaxActions(n int) Option {
	return func(g *Governor) {
		if n > 0 {
			g.maxActions = n
		}
	}
}

// --- Event Bus ---

type eventBus struct {
	mu     sync.RWMutex
	subs   map[uint64]func(Event)
	nextID uint64
}

func newEventBus() *eventBus {
	return &eventBus{subs: make(map[uint64]func(Event))}
}

func (b *eventBus) emit(e Event) {
	e.Time = time.Now()
	b.mu.RLock()
	fns := make([]func(Event), 0, len(b.subs))
	for _, fn := range b.subs {
		fns = append(fns, fn)
	}
	b.mu.RUnlock()
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			fn(e)
		}()
	}
}

func (b *eventBus) subscribe(fn func(Event)) func() {
	b.mu.Lock()
	id := b.nextID
	b.nextID++
	b.subs[id] = fn
	b.mu.Unlock()
	return func() {
		b.mu.Lock()
		delete(b.subs, id)
		b.mu.Unlock()
	}
}

// --- Governor ---

// Governor enforces policies across ecosystems.
type Governor struct {
	mu          sync.RWMutex
	ecosystems  map[string]Ecosystem
	policies    map[string]Policy
	audits      []AuditResult
	autoEnforce bool
	maxActions  int
	cascade     int // how many steps deep a change is followed (the spec's cascadeDepth)
	events      *eventBus
}

// New creates a Governor with the given options.
func New(opts ...Option) *Governor {
	g := &Governor{
		ecosystems: make(map[string]Ecosystem),
		policies:   make(map[string]Policy),
		maxActions: 50,
		cascade:    3,
		events:     newEventBus(),
	}
	for _, opt := range opts {
		opt(g)
	}
	return g
}

// AddEcosystem registers an ecosystem for governance.
func (g *Governor) AddEcosystem(eco Ecosystem) error {
	if eco == nil {
		return fmt.Errorf("ecosystem must not be nil")
	}
	name := eco.Name()
	if name == "" {
		return fmt.Errorf("ecosystem name must not be empty")
	}

	g.mu.Lock()
	g.ecosystems[name] = eco
	g.mu.Unlock()

	g.events.emit(Event{Type: "ecosystem:added", Message: name})
	return nil
}

// RemoveEcosystem removes an ecosystem by name.
func (g *Governor) RemoveEcosystem(name string) bool {
	g.mu.Lock()
	_, ok := g.ecosystems[name]
	if ok {
		delete(g.ecosystems, name)
	}
	g.mu.Unlock()

	if ok {
		g.events.emit(Event{Type: "ecosystem:removed", Message: name})
	}
	return ok
}

// AddPolicy registers a governance policy.
func (g *Governor) AddPolicy(p Policy) error {
	if p.Name == "" {
		return fmt.Errorf("policy name must not be empty")
	}

	g.mu.Lock()
	g.policies[p.Name] = p
	g.mu.Unlock()

	g.events.emit(Event{Type: "policy:added", Message: p.Name})
	return nil
}

// RemovePolicy removes a policy by name.
func (g *Governor) RemovePolicy(name string) bool {
	g.mu.Lock()
	_, ok := g.policies[name]
	if ok {
		delete(g.policies, name)
	}
	g.mu.Unlock()

	if ok {
		g.events.emit(Event{Type: "policy:removed", Message: name})
	}
	return ok
}

// Policies returns all registered policies.
func (g *Governor) Policies() []Policy {
	g.mu.RLock()
	defer g.mu.RUnlock()
	result := make([]Policy, 0, len(g.policies))
	for _, p := range g.policies {
		result = append(result, p)
	}
	return result
}

// Audit runs all policies against all ecosystems and returns violations
// and recommended actions.
func (g *Governor) Audit(ctx context.Context) (*AuditResult, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("audit cancelled: %w", ctx.Err())
	default:
	}

	g.mu.RLock()
	ecos := make(map[string]Ecosystem, len(g.ecosystems))
	for k, v := range g.ecosystems {
		ecos[k] = v
	}
	policies := make([]Policy, 0, len(g.policies))
	for _, p := range g.policies {
		if p.Enabled {
			policies = append(policies, p)
		}
	}
	g.mu.RUnlock()

	if len(ecos) == 0 {
		return nil, fmt.Errorf("no ecosystems registered")
	}

	g.events.emit(Event{
		Type:    "audit:started",
		Message: fmt.Sprintf("%d ecosystems, %d policies", len(ecos), len(policies)),
	})

	// Fetch primitives concurrently.
	type result struct {
		name  string
		prims []Primitive
		err   error
	}

	ch := make(chan result, len(ecos))
	for name, eco := range ecos {
		go func(n string, e Ecosystem) {
			prims, err := e.Primitives(ctx)
			ch <- result{name: n, prims: prims, err: err}
		}(name, eco)
	}

	allPrims := make(map[string][]Primitive)
	var errs []string
	for range ecos {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allPrims[r.name] = r.prims
	}

	if len(allPrims) == 0 {
		return nil, fmt.Errorf("all ecosystems failed: %s", strings.Join(errs, "; "))
	}

	// Check policies.
	var violations []Violation
	total := 0

	for ecoName, prims := range allPrims {
		for _, prim := range prims {
			total++
			for _, pol := range policies {
				if v := checkPolicy(pol, prim, ecoName); v != nil {
					violations = append(violations, *v)
				}
			}
		}
	}

	sort.Slice(violations, func(i, j int) bool {
		return violations[i].Severity > violations[j].Severity
	})

	// Generate actions.
	var actions []Action
	if g.autoEnforce {
		actions = g.generateActions(violations)
	}

	compliant := total
	violatedPrims := make(map[string]bool)
	for _, v := range violations {
		violatedPrims[v.Ecosystem+":"+v.Primitive] = true
	}
	compliant = total - len(violatedPrims)

	audit := AuditResult{
		Violations: violations,
		Actions:    actions,
		Compliant:  compliant,
		Total:      total,
		AuditedAt:  time.Now(),
	}

	g.mu.Lock()
	g.audits = append(g.audits, audit)
	g.mu.Unlock()

	g.events.emit(Event{
		Type:    "audit:completed",
		Message: fmt.Sprintf("%d violations, %d actions, %d/%d compliant", len(violations), len(actions), compliant, total),
	})

	return &audit, nil
}

func checkPolicy(pol Policy, prim Primitive, ecoName string) *Violation {
	switch pol.Kind {
	case PolicyMinScore:
		if prim.Score < pol.Threshold {
			return &Violation{
				Policy:    pol.Name,
				Primitive: prim.Name,
				Ecosystem: ecoName,
				Reason:    fmt.Sprintf("score %.1f < %.1f", prim.Score, pol.Threshold),
				Severity:  pol.Threshold - prim.Score,
			}
		}
	case PolicyMinUsage:
		if float64(prim.UsageCount) < pol.Threshold {
			return &Violation{
				Policy:    pol.Name,
				Primitive: prim.Name,
				Ecosystem: ecoName,
				Reason:    fmt.Sprintf("usage %d < %.0f", prim.UsageCount, pol.Threshold),
				Severity:  (pol.Threshold - float64(prim.UsageCount)) / (pol.Threshold + 1),
			}
		}
	case PolicyMaxLevel:
		if float64(prim.Level) > pol.Threshold {
			return &Violation{
				Policy:    pol.Name,
				Primitive: prim.Name,
				Ecosystem: ecoName,
				Reason:    fmt.Sprintf("level %d > %.0f", prim.Level, pol.Threshold),
				Severity:  float64(prim.Level) - pol.Threshold,
			}
		}
	case PolicyDeprecateOld:
		if prim.Deprecated {
			return &Violation{
				Policy:    pol.Name,
				Primitive: prim.Name,
				Ecosystem: ecoName,
				Reason:    "primitive is deprecated but still present",
				Severity:  0.5,
			}
		}
	}
	return nil
}

// generateActions maps violations to governance actions.
func (g *Governor) generateActions(violations []Violation) []Action {
	now := time.Now()
	var actions []Action

	seen := make(map[string]bool)
	for _, v := range violations {
		if len(actions) >= g.maxActions {
			break
		}
		key := v.Ecosystem + ":" + v.Primitive
		if seen[key] {
			continue
		}
		seen[key] = true

		var kind ActionKind
		switch {
		case v.Severity > 2.0:
			kind = ActionQuarantine
		case v.Severity > 1.0:
			kind = ActionDeprecate
		default:
			kind = ActionDeprecate
		}

		actions = append(actions, Action{
			Kind:      kind,
			Primitive: v.Primitive,
			Ecosystem: v.Ecosystem,
			Reason:    v.Reason,
			Time:      now,
		})

		g.events.emit(Event{Type: "action:generated", Message: fmt.Sprintf("%s %s in %s", kind, v.Primitive, v.Ecosystem)})
	}

	return actions
}

// Approve manually approves a primitive, recording an approve action.
func (g *Governor) Approve(primitive, ecosystem, reason string) Action {
	a := Action{
		Kind:      ActionApprove,
		Primitive: primitive,
		Ecosystem: ecosystem,
		Reason:    reason,
		Time:      time.Now(),
	}

	g.events.emit(Event{Type: "action:approve", Message: fmt.Sprintf("%s in %s", primitive, ecosystem)})
	return a
}

// Promote manually promotes a primitive, recording a promote action.
func (g *Governor) Promote(primitive, ecosystem, reason string) Action {
	a := Action{
		Kind:      ActionPromote,
		Primitive: primitive,
		Ecosystem: ecosystem,
		Reason:    reason,
		Time:      time.Now(),
	}

	g.events.emit(Event{Type: "action:promote", Message: fmt.Sprintf("%s in %s", primitive, ecosystem)})
	return a
}

// Audits returns all audit results.
func (g *Governor) Audits() []AuditResult {
	g.mu.RLock()
	defer g.mu.RUnlock()
	result := make([]AuditResult, len(g.audits))
	copy(result, g.audits)
	return result
}

// Status returns the governor's current status.
func (g *Governor) Status() Status {
	g.mu.RLock()
	defer g.mu.RUnlock()

	totalViolations := 0
	totalActions := 0
	for _, a := range g.audits {
		totalViolations += len(a.Violations)
		totalActions += len(a.Actions)
	}

	return Status{
		Ecosystems:      len(g.ecosystems),
		Policies:        len(g.policies),
		TotalAudits:     len(g.audits),
		TotalViolations: totalViolations,
		TotalActions:    totalActions,
	}
}

// On subscribes to governor events. Returns an unsubscribe function.
func (g *Governor) On(fn func(Event)) func() {
	return g.events.subscribe(fn)
}

// Affected is a primitive a change reaches, with the fewest steps it takes.
type Affected struct {
	Name     string `json:"name"`
	Distance int    `json:"distance"`
}

// Cascade gives every primitive a change to name reaches through what composes from it, in 1 to
// the cascade depth steps, each once with its fewest steps, by distance then name; never name
// itself. It fails when no primitive of the governed ecosystems has that name. The rules are proved
// in Lean (Level8.lean, `governor_*`). Added 29 Nov 2026: the Go governor had no cascade check.
func (g *Governor) Cascade(ctx context.Context, name string) ([]Affected, error) {
	g.mu.RLock()
	ecos := make([]Ecosystem, 0, len(g.ecosystems))
	for _, e := range g.ecosystems {
		ecos = append(ecos, e)
	}
	depth := g.cascade
	g.mu.RUnlock()

	dependents := map[string][]string{}
	found := false
	for _, e := range ecos {
		prims, err := e.Primitives(ctx)
		if err != nil {
			return nil, fmt.Errorf("ecosystem %s: %w", e.Name(), err)
		}
		for _, p := range prims {
			if p.Name == name {
				found = true
			}
			for _, d := range p.ComposesFrom {
				dependents[d] = append(dependents[d], p.Name)
			}
		}
	}
	if !found {
		return nil, fmt.Errorf("primitive %q not found", name)
	}

	seen := map[string]bool{name: true}
	frontier := []string{name}
	var out []Affected
	for distance := 1; distance <= depth && len(frontier) > 0; distance++ {
		var next []string
		for _, n := range frontier {
			for _, d := range dependents[n] {
				if !seen[d] {
					seen[d] = true
					next = append(next, d)
					out = append(out, Affected{Name: d, Distance: distance})
				}
			}
		}
		frontier = next
	}
	sort.Slice(out, func(i, j int) bool {
		if out[i].Distance != out[j].Distance {
			return out[i].Distance < out[j].Distance
		}
		return out[i].Name < out[j].Name
	})
	return out, nil
}
