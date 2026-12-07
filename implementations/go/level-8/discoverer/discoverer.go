// Package discoverer finds gaps in what the registries hold: two primitives
// that are often composed together while no primitive is dedicated to the
// pair. Each gap gets one proposal for a new primitive, and a council decides
// each proposal.
//
// The rules are proved in Lean on a small model
// (proofs/lean/Uncode/Level8.lean, discoverer_*), and this code is compared
// with those definitions by scripts/discoverer_diff.py.
//
// Until 7 Dec 2026 this package was another brick under the same name: it
// looked for domains and levels with few primitives and scored candidates by
// tags, and never counted a composition. The spec asks for "frequent
// compositions that lack a dedicated primitive", which is what the TypeScript
// discoverer did, so that design is now the one in every language.
//
// Composes from:
//   - L7 registry (where the primitives come from)
//   - L6 council (who decides a proposal)
package discoverer

import (
	"errors"
	"fmt"
	"math"
	"sort"
	"sync"
	"time"
)

// --- Types ---

// Primitive is a primitive as a registry lists it.
type Primitive struct {
	Name         string   `json:"name"`
	Level        int      `json:"level"`
	Lang         string   `json:"lang"`
	ComposesFrom []string `json:"composes_from"`
	Tags         []string `json:"tags"`
	Score        float64  `json:"score"`
}

// Registry is what the discoverer reads: an id, and the primitives as they are now.
type Registry interface {
	ID() string
	List() []Primitive
}

// Gap is two primitives often composed together with no primitive dedicated to the pair.
type Gap struct {
	Pair           [2]string `json:"pair"`
	Frequency      int       `json:"frequency"`
	SuggestedName  string    `json:"suggested_name"`
	SuggestedLevel int       `json:"suggested_level"`
}

// ProposalStatus is where a proposal is. Submitted is seen only while the council is asked.
type ProposalStatus string

const (
	Draft     ProposalStatus = "draft"
	Submitted ProposalStatus = "submitted"
	Accepted  ProposalStatus = "accepted"
	Rejected  ProposalStatus = "rejected"
)

// Proposal is a proposal for the primitive a gap asks for.
type Proposal struct {
	ID              string         `json:"id"`
	Name            string         `json:"name"`
	Level           int            `json:"level"`
	ComposesFrom    [2]string      `json:"composes_from"`
	Description     string         `json:"description"`
	Rationale       string         `json:"rationale"`
	Gap             Gap            `json:"gap"`
	Status          ProposalStatus `json:"status"`
	CreatedAt       time.Time      `json:"created_at"`
	EvaluationScore *float64       `json:"evaluation_score,omitempty"`
	RejectionReason string         `json:"rejection_reason,omitempty"`
}

// Verdict is what a council says of a proposal.
type Verdict struct {
	Accepted bool
	Score    float64
	Feedback string
}

// Council decides a proposal. An error means it decided nothing.
type Council interface {
	Evaluate(p Proposal) (Verdict, error)
}

// CouncilFunc makes a function a Council.
type CouncilFunc func(p Proposal) (Verdict, error)

// Evaluate calls the function.
func (f CouncilFunc) Evaluate(p Proposal) (Verdict, error) { return f(p) }

// Status holds the counts. Draft + Submitted + Accepted + Rejected = Proposals.
type Status struct {
	Registries int `json:"registries"`
	Gaps       int `json:"gaps"`
	Proposals  int `json:"proposals"`
	Accepted   int `json:"accepted"`
	Rejected   int `json:"rejected"`
	Draft      int `json:"draft"`
	Submitted  int `json:"submitted"`
}

// Event is what a listener gets. Type is "gap:detected", "proposal:created",
// "proposal:submitted", "proposal:accepted" or "proposal:rejected".
type Event struct {
	Type     string
	Gap      *Gap
	Proposal *Proposal
	Score    float64
	Reason   string
	Time     time.Time
}

// Errors of Submit.
var (
	ErrNotFound  = errors.New("proposal not found")
	ErrNotDraft  = errors.New("proposal is not in draft status")
	ErrNoCouncil = errors.New("cannot be submitted: no council")
)

// Option configures a Discoverer.
type Option func(*Discoverer)

// WithGapThreshold sets how many primitives must compose from a pair
// (default 2). Below 1 counts as 1.
func WithGapThreshold(n int) Option {
	return func(d *Discoverer) {
		if n < 1 {
			n = 1
		}
		d.threshold = n
	}
}

// WithCouncil sets who decides when Submit is given no council.
func WithCouncil(c Council) Option {
	return func(d *Discoverer) { d.council = c }
}

// WithAcceptanceThreshold sets the least score that accepts (default 0.6).
func WithAcceptanceThreshold(s float64) Option {
	return func(d *Discoverer) { d.accept = s }
}

// --- The gaps ---

// FindGaps gives the gaps (Level8.lean, dsGaps): the pairs of two different
// names that at least threshold primitives compose from, that no primitive
// composes from alone, and whose joined name no primitive has; most frequent
// first, ties in the order of the names.
func FindGaps(primitives []Primitive, threshold int) []Gap {
	names := make(map[string]bool, len(primitives))
	sets := make([]map[string]bool, len(primitives))
	counts := map[[2]string]int{}
	for i, p := range primitives {
		names[p.Name] = true
		set := make(map[string]bool, len(p.ComposesFrom))
		for _, d := range p.ComposesFrom {
			set[d] = true
		}
		sets[i] = set
		deps := make([]string, 0, len(set))
		for d := range set {
			deps = append(deps, d)
		}
		sort.Strings(deps)
		for a := 0; a < len(deps); a++ {
			for b := a + 1; b < len(deps); b++ {
				counts[[2]string{deps[a], deps[b]}]++
			}
		}
	}
	gaps := []Gap{}
	for pair, n := range counts {
		if n < threshold || names[pair[0]+"-"+pair[1]] {
			continue
		}
		covered := false
		for _, set := range sets {
			if len(set) == 2 && set[pair[0]] && set[pair[1]] {
				covered = true
				break
			}
		}
		if covered {
			continue
		}
		level := 0
		for _, p := range primitives {
			if (p.Name == pair[0] || p.Name == pair[1]) && p.Level > level {
				level = p.Level
			}
		}
		gaps = append(gaps, Gap{Pair: pair, Frequency: n, SuggestedName: pair[0] + "-" + pair[1], SuggestedLevel: level + 1})
	}
	sort.Slice(gaps, func(i, j int) bool {
		if gaps[i].Frequency != gaps[j].Frequency {
			return gaps[i].Frequency > gaps[j].Frequency
		}
		if gaps[i].Pair[0] != gaps[j].Pair[0] {
			return gaps[i].Pair[0] < gaps[j].Pair[0]
		}
		return gaps[i].Pair[1] < gaps[j].Pair[1]
	})
	return gaps
}

// --- Discoverer ---

type listener struct {
	id uint64
	fn func(Event)
}

// Discoverer finds gaps and keeps their proposals. Safe for use from several goroutines.
type Discoverer struct {
	mu         sync.Mutex
	threshold  int
	council    Council
	accept     float64
	registries map[string]Registry
	order      []string
	gaps       []Gap
	seen       map[[2]string]bool
	proposals  []*Proposal
	byID       map[string]*Proposal
	listeners  map[string][]listener
	nextID     uint64
	counter    int
}

// New creates a Discoverer.
func New(opts ...Option) *Discoverer {
	d := &Discoverer{
		threshold:  2,
		accept:     0.6,
		registries: map[string]Registry{},
		gaps:       []Gap{},
		seen:       map[[2]string]bool{},
		byID:       map[string]*Proposal{},
		listeners:  map[string][]listener{},
	}
	for _, opt := range opts {
		opt(d)
	}
	return d
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (d *Discoverer) emit(e Event) {
	e.Time = time.Now()
	d.mu.Lock()
	fns := append([]listener(nil), d.listeners[e.Type]...)
	d.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (d *Discoverer) On(event string, fn func(Event)) func() {
	d.mu.Lock()
	d.nextID++
	id := d.nextID
	d.listeners[event] = append(d.listeners[event], listener{id, fn})
	d.mu.Unlock()
	return func() {
		d.mu.Lock()
		defer d.mu.Unlock()
		ls := d.listeners[event]
		for i, l := range ls {
			if l.id == id {
				d.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// AddRegistry adds a registry. Its id must not be empty or already there.
func (d *Discoverer) AddRegistry(r Registry) error {
	if r == nil || r.ID() == "" {
		return fmt.Errorf("registry id must be a non-empty string")
	}
	d.mu.Lock()
	defer d.mu.Unlock()
	if _, ok := d.registries[r.ID()]; ok {
		return fmt.Errorf("registry '%s' already registered", r.ID())
	}
	d.registries[r.ID()] = r
	d.order = append(d.order, r.ID())
	return nil
}

// RemoveRegistry removes a registry. True when it was there.
func (d *Discoverer) RemoveRegistry(id string) bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	if _, ok := d.registries[id]; !ok {
		return false
	}
	delete(d.registries, id)
	for i, x := range d.order {
		if x == id {
			d.order = append(d.order[:i:i], d.order[i+1:]...)
			break
		}
	}
	return true
}

// scan does the work of Scan and gives the fresh gaps; the caller emits.
func (d *Discoverer) scan() []Gap {
	d.mu.Lock()
	regs := make([]Registry, 0, len(d.order))
	for _, id := range d.order {
		regs = append(regs, d.registries[id])
	}
	d.mu.Unlock()
	var prims []Primitive
	for _, r := range regs { // outside the lock: a registry may call back
		prims = append(prims, r.List()...)
	}
	d.mu.Lock()
	defer d.mu.Unlock()
	now := FindGaps(prims, d.threshold)
	d.gaps = now
	fresh := []Gap{}
	for _, g := range now {
		if !d.seen[g.Pair] {
			d.seen[g.Pair] = true
			fresh = append(fresh, g)
		}
	}
	return fresh
}

// Scan looks at the registries as they are now. Gaps() is then the gaps of
// this moment: a gap that a new primitive covers goes, and a frequency follows
// the registries. It returns the gaps this discoverer had never found before,
// and emits "gap:detected" for each of them.
func (d *Discoverer) Scan() []Gap {
	fresh := d.scan()
	for i := range fresh {
		g := fresh[i]
		d.emit(Event{Type: "gap:detected", Gap: &g})
	}
	return fresh
}

// Gaps gives the gaps of the last scan, most frequent first.
func (d *Discoverer) Gaps() []Gap {
	d.mu.Lock()
	defer d.mu.Unlock()
	return append([]Gap{}, d.gaps...)
}

// Propose scans, then makes a draft for each gap that has no proposal yet. A
// gap gets one proposal, whatever became of it. It returns the new ones.
func (d *Discoverer) Propose() []Proposal {
	d.Scan()
	d.mu.Lock()
	proposed := map[[2]string]bool{}
	for _, p := range d.proposals {
		proposed[p.Gap.Pair] = true
	}
	created := []Proposal{}
	for _, g := range d.gaps {
		if proposed[g.Pair] {
			continue
		}
		d.counter++
		p := &Proposal{
			ID:           fmt.Sprintf("proposal-%d", d.counter),
			Name:         g.SuggestedName,
			Level:        g.SuggestedLevel,
			ComposesFrom: g.Pair,
			Description:  fmt.Sprintf("Primitive that unifies %s and %s composition pattern", g.Pair[0], g.Pair[1]),
			Rationale:    fmt.Sprintf("Pair (%s, %s) co-occurs %d times without a dedicated primitive", g.Pair[0], g.Pair[1], g.Frequency),
			Gap:          g,
			Status:       Draft,
			CreatedAt:    time.Now(),
		}
		d.proposals = append(d.proposals, p)
		d.byID[p.ID] = p
		created = append(created, *p)
	}
	d.mu.Unlock()
	for i := range created { // told once all are in place
		p := created[i]
		d.emit(Event{Type: "proposal:created", Proposal: &p})
	}
	return created
}

// Submit asks a council to decide a draft: the one given here, else the one
// of WithCouncil. It gives ErrNotFound, ErrNotDraft or ErrNoCouncil (wrapped)
// when it cannot. A council that fails or panics has decided nothing: the
// proposal is a draft again and the error is returned.
func (d *Discoverer) Submit(id string, council ...Council) (Proposal, error) {
	d.mu.Lock()
	p, ok := d.byID[id]
	if !ok {
		d.mu.Unlock()
		return Proposal{}, fmt.Errorf("proposal '%s': %w", id, ErrNotFound)
	}
	if p.Status != Draft {
		cur := *p
		d.mu.Unlock()
		return cur, fmt.Errorf("proposal '%s': %w (current: %s)", id, ErrNotDraft, cur.Status)
	}
	judge := d.council
	if len(council) > 0 && council[0] != nil {
		judge = council[0]
	}
	if judge == nil {
		cur := *p
		d.mu.Unlock()
		return cur, fmt.Errorf("proposal '%s': %w", id, ErrNoCouncil)
	}
	p.Status = Submitted
	asked := *p
	d.mu.Unlock()
	d.emit(Event{Type: "proposal:submitted", Proposal: &asked})

	verdict, err := evaluate(judge, asked)

	d.mu.Lock()
	if err != nil {
		p.Status = Draft
		cur := *p
		d.mu.Unlock()
		return cur, err
	}
	hasScore := !math.IsNaN(verdict.Score) && !math.IsInf(verdict.Score, 0)
	if hasScore {
		s := verdict.Score
		p.EvaluationScore = &s
	} else {
		p.EvaluationScore = nil
	}
	ev := Event{Score: verdict.Score}
	if verdict.Accepted && hasScore && verdict.Score >= d.accept {
		p.Status = Accepted
		ev.Type = "proposal:accepted"
	} else {
		p.Status = Rejected
		p.RejectionReason = rejectionReason(verdict, hasScore, d.accept)
		ev.Type = "proposal:rejected"
		ev.Reason = p.RejectionReason
	}
	cur := *p
	d.mu.Unlock()
	ev.Proposal = &cur
	d.emit(ev)
	return cur, nil
}

func rejectionReason(v Verdict, hasScore bool, threshold float64) string {
	switch {
	case v.Feedback != "":
		return v.Feedback
	case !v.Accepted:
		return "Rejected by the council"
	case !hasScore:
		return "No score given"
	default:
		return fmt.Sprintf("Score %v below threshold %v", v.Score, threshold)
	}
}

func evaluate(c Council, p Proposal) (v Verdict, err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("the council panicked: %v", r)
		}
	}()
	return c.Evaluate(p)
}

// SubmitAll submits every draft, oldest first. It stops at the first submit
// that fails and returns what was decided until then with the error.
func (d *Discoverer) SubmitAll(council ...Council) ([]Proposal, error) {
	d.mu.Lock()
	ids := []string{}
	for _, p := range d.proposals {
		if p.Status == Draft {
			ids = append(ids, p.ID)
		}
	}
	d.mu.Unlock()
	out := []Proposal{}
	for _, id := range ids {
		p, err := d.Submit(id, council...)
		if err != nil {
			return out, err
		}
		out = append(out, p)
	}
	return out, nil
}

// Proposals gives a copy of every proposal, oldest first.
func (d *Discoverer) Proposals() []Proposal {
	d.mu.Lock()
	defer d.mu.Unlock()
	out := make([]Proposal, len(d.proposals))
	for i, p := range d.proposals {
		out[i] = *p
	}
	return out
}

// Status gives the counts.
func (d *Discoverer) Status() Status {
	d.mu.Lock()
	defer d.mu.Unlock()
	s := Status{Registries: len(d.registries), Gaps: len(d.gaps), Proposals: len(d.proposals)}
	for _, p := range d.proposals {
		switch p.Status {
		case Draft:
			s.Draft++
		case Submitted:
			s.Submitted++
		case Accepted:
			s.Accepted++
		case Rejected:
			s.Rejected++
		}
	}
	return s
}

// Destroy forgets the registries, gaps, proposals and listeners.
func (d *Discoverer) Destroy() {
	d.mu.Lock()
	defer d.mu.Unlock()
	d.registries = map[string]Registry{}
	d.order = nil
	d.gaps = []Gap{}
	d.seen = map[[2]string]bool{}
	d.proposals = nil
	d.byID = map[string]*Proposal{}
	d.listeners = map[string][]listener{}
}
