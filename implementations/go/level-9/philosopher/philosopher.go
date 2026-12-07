// Package philosopher questions the structure of a system and shows what a
// change to it would do. It is given a description of a system (primitives,
// what each depends on, rules), asks the questions that weigh most, simulates
// a removal, a merge or a move to another level without changing anything,
// and makes proposals that carry their simulations and a recommendation.
//
// The rules are proved in Lean on a small model
// (proofs/lean/Uncode/Level9.lean, philosopher_*), and this code is compared
// with those definitions by scripts/philosopher_diff.py.
//
// Until 8 Dec 2026 this package was another brick under the same name: it
// read "assumptions" with a confidence from sources, challenged the less
// certain ones and made scenarios and proposals from scores. It loaded no
// system and simulated no structural change. The TypeScript and Python
// philosophers had one shape (load a system, generate questions, simulate a
// removal, a merge and a restructure, propose), which is what the spec's
// purpose asks for, so that design is now the one in every language.
//
// Composes from:
//   - L8 governor (the rules)
//   - L8 observer (what depends on what)
package philosopher

import (
	"errors"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Primitive is a primitive of the system: its name, its level and the names it depends on.
type Primitive struct {
	Name        string   `json:"name"`
	Level       int      `json:"level"`
	DependsOn   []string `json:"depends_on"`
	Tags        []string `json:"tags,omitempty"`
	Essential   bool     `json:"essential,omitempty"`
	Description string   `json:"description,omitempty"`
}

// Rule is a rule of the system and the primitives it is about.
type Rule struct {
	Name        string   `json:"name"`
	Description string   `json:"description,omitempty"`
	AppliesTo   []string `json:"applies_to"`
}

// System is the system the philosopher looks at.
type System struct {
	Name       string      `json:"name"`
	Primitives []Primitive `json:"primitives"`
	Rules      []Rule      `json:"rules"`
}

// Impact is how much of the system a change touches.
type Impact string

// The impacts, least first.
const (
	None     Impact = "none"
	Low      Impact = "low"
	Medium   Impact = "medium"
	High     Impact = "high"
	Critical Impact = "critical"
)

var impacts = []Impact{None, Low, Medium, High, Critical}

func rank(i Impact) int {
	for k, v := range impacts {
		if v == i {
			return k
		}
	}
	return 0
}

// Recommendation is what the philosopher says of a proposal.
type Recommendation string

// The recommendations.
const (
	Proceed Recommendation = "proceed"
	Defer   Recommendation = "defer"
	Reject  Recommendation = "reject"
)

// QuestionKind is what a question is about.
type QuestionKind string

// The kinds of question.
const (
	Foundation QuestionKind = "foundation" // what rests on this primitive
	Necessity  QuestionKind = "necessity"  // nothing depends on this primitive
	Redundancy QuestionKind = "redundancy" // two primitives of one level share dependencies
	Missing    QuestionKind = "missing"    // a dependency that is not in the system
	Coherence  QuestionKind = "coherence"  // a rule about a primitive that is not in the system
)

// Question is a question about the system. Weight is what ranks it; Other is
// the second name the question is about (the other primitive, the missing
// name), or "".
type Question struct {
	Kind   QuestionKind `json:"kind"`
	Target string       `json:"target"`
	Other  string       `json:"other"`
	Weight int          `json:"weight"`
	Text   string       `json:"text"`
}

// Kind of a simulation or of a change.
type Kind string

// The kinds of change.
const (
	Removal     Kind = "removal"
	Merge       Kind = "merge"
	Restructure Kind = "restructure"
)

// Simulation is what a change would do. Affected is, for a removal, the
// primitives that rest on the target, nearest first; for a merge, the
// primitives that refer to one of the two; for a restructure, the primitives
// whose level order the move breaks. The other fields are filled for their
// kind only.
type Simulation struct {
	Kind        Kind     `json:"kind"`
	Target      string   `json:"target"`
	Affected    []string `json:"affected"`
	Impact      Impact   `json:"impact"`
	Description string   `json:"description"`
	// removal
	CascadeDepth       int `json:"cascade_depth"`
	BrokenDependencies int `json:"broken_dependencies"`
	// merge
	Other                  string   `json:"other,omitempty"`
	MergedName             string   `json:"merged_name,omitempty"`
	DependsOn              []string `json:"depends_on,omitempty"`
	EliminatedDependencies int      `json:"eliminated_dependencies"`
	// restructure
	FromLevel int      `json:"from_level"`
	ToLevel   int      `json:"to_level"`
	Rules     []string `json:"rules,omitempty"`
}

// Change is one change of a proposal. Other is the second primitive of a
// merge; ToLevel the level of a restructure.
type Change struct {
	Kind    Kind   `json:"kind"`
	Target  string `json:"target"`
	Other   string `json:"other,omitempty"`
	ToLevel int    `json:"to_level,omitempty"`
}

// Proposal is a proposal: its changes, the simulation of each, the worst
// impact among them and what the philosopher recommends.
type Proposal struct {
	ID             string         `json:"id"`
	Title          string         `json:"title"`
	Changes        []Change       `json:"changes"`
	Simulations    []Simulation   `json:"simulations"`
	Impact         Impact         `json:"impact"`
	Recommendation Recommendation `json:"recommendation"`
	Description    string         `json:"description"`
	CreatedAt      time.Time      `json:"created_at"`
}

// Status is the counts.
type Status struct {
	Loaded      bool   `json:"loaded"`
	SystemName  string `json:"system_name"`
	Primitives  int    `json:"primitives"`
	Rules       int    `json:"rules"`
	Questions   int    `json:"questions"`
	Simulations int    `json:"simulations"`
	Proposals   int    `json:"proposals"`
}

// Event is what a listener gets. Type is "system:loaded",
// "question:generated", "simulation:complete" or "proposal:created".
type Event struct {
	Type       string
	System     string
	Question   *Question
	Simulation *Simulation
	Proposal   *Proposal
	Time       time.Time
}

// The errors, wrapped with what they are about.
var (
	ErrNoSystem  = errors.New("no system loaded")
	ErrNotFound  = errors.New("primitive not found in system")
	ErrBadSystem = errors.New("system description not valid")
	ErrBadChange = errors.New("change not valid")
)

// Option configures a Philosopher.
type Option func(*Philosopher)

// WithMaxSimulationDepth sets how many steps of dependents a simulation
// follows (default 5). A value below 1 is ignored.
func WithMaxSimulationDepth(n int) Option {
	return func(p *Philosopher) {
		if n >= 1 {
			p.depth = n
		}
	}
}

// WithMaxQuestions sets how many questions are asked at most (default 10). A
// value below 1 is ignored.
func WithMaxQuestions(n int) Option {
	return func(p *Philosopher) {
		if n >= 1 {
			p.budget = n
		}
	}
}

// --- The model (Level9.lean) ---

func has(xs []string, x string) bool {
	for _, v := range xs {
		if v == x {
			return true
		}
	}
	return false
}

func distinct(xs []string) []string {
	out := []string{}
	for _, x := range xs {
		if !has(out, x) {
			out = append(out, x)
		}
	}
	return out
}

// CascadeLayers is what rests on target, step by step (phLayers): the first
// list is the primitives that depend on the target, the next those that
// depend on one of the first and were not met yet, and so on for at most
// depth steps. Each list is in the order of the system; the target is in none.
func CascadeLayers(primitives []Primitive, target string, depth int) [][]string {
	seen := map[string]bool{target: true}
	frontier := map[string]bool{target: true}
	layers := [][]string{}
	for i := 0; i < depth; i++ {
		next := []string{}
		for _, p := range primitives {
			if seen[p.Name] {
				continue
			}
			for _, d := range p.DependsOn {
				if frontier[d] {
					next = append(next, p.Name)
					break
				}
			}
		}
		if len(next) == 0 {
			break
		}
		layers = append(layers, next)
		frontier = map[string]bool{}
		for _, n := range next {
			seen[n] = true
			frontier[n] = true
		}
	}
	return layers
}

// ImpactLevel is how much affected of total primitives is (phImpact): none
// for 0, low below a tenth, medium below three tenths, high below six tenths,
// critical from there. Whole numbers only, so that every language draws the
// lines at the same place.
func ImpactLevel(affected, total int) Impact {
	switch {
	case affected <= 0:
		return None
	case 10*affected < total:
		return Low
	case 10*affected < 3*total:
		return Medium
	case 10*affected < 6*total:
		return High
	}
	return Critical
}

// WorstImpact is the worst of some impacts (phWorst); none when there is none.
func WorstImpact(is []Impact) Impact {
	worst := 0
	for _, i := range is {
		if r := rank(i); r > worst {
			worst = r
		}
	}
	return impacts[worst]
}

// Recommend says proceed on none or low, defer on medium, reject on high or
// critical (phRecommend).
func Recommend(i Impact) Recommendation {
	switch r := rank(i); {
	case r <= 1:
		return Proceed
	case r == 2:
		return Defer
	}
	return Reject
}

// CandidateQuestions is every question the system raises (phCandidates),
// before ranking: what rests on each primitive, each primitive nothing
// depends on, each pair of one level sharing two dependencies or more, each
// dependency that is not in the system, each rule about a name that is not.
func CandidateQuestions(sys System, depth int) []Question {
	prims := sys.Primitives
	names := map[string]bool{}
	reach := map[string]int{}
	for _, p := range prims {
		names[p.Name] = true
	}
	for _, p := range prims {
		n := 0
		for _, layer := range CascadeLayers(prims, p.Name, depth) {
			n += len(layer)
		}
		reach[p.Name] = n
	}
	out := []Question{}
	for _, p := range prims {
		if n := reach[p.Name]; n >= 1 {
			out = append(out, Question{Foundation, p.Name, "", n,
				fmt.Sprintf("What would break if %s were removed? %d of %d primitives rest on it.", p.Name, n, len(prims))})
		}
	}
	for _, p := range prims {
		used := false
		for _, q := range prims {
			if q.Name != p.Name && has(q.DependsOn, p.Name) {
				used = true
				break
			}
		}
		if !p.Essential && !used {
			out = append(out, Question{Necessity, p.Name, "", 1,
				fmt.Sprintf("Is %s necessary? Nothing depends on it.", p.Name)})
		}
	}
	for i, p := range prims {
		for _, q := range prims[i+1:] {
			if p.Level != q.Level {
				continue
			}
			shared := 0
			for _, d := range distinct(p.DependsOn) {
				if has(q.DependsOn, d) {
					shared++
				}
			}
			if shared >= 2 {
				out = append(out, Question{Redundancy, p.Name, q.Name, shared,
					fmt.Sprintf("Are %s and %s redundant? They share %d dependencies.", p.Name, q.Name, shared)})
			}
		}
	}
	for _, p := range prims {
		for _, d := range distinct(p.DependsOn) {
			if !names[d] {
				out = append(out, Question{Missing, p.Name, d, 1 + reach[p.Name],
					fmt.Sprintf("%s depends on %s, which is not in the system.", p.Name, d)})
			}
		}
	}
	for _, r := range sys.Rules {
		for _, t := range distinct(r.AppliesTo) {
			if !names[t] {
				out = append(out, Question{Coherence, r.Name, t, 1,
					fmt.Sprintf("Rule \"%s\" applies to %s, which is not in the system.", r.Name, t)})
			}
		}
	}
	return out
}

// RankQuestions is the budget heaviest candidates, heaviest first, those of
// one weight in the order they came (phRank).
func RankQuestions(candidates []Question, budget int) []Question {
	out := append([]Question{}, candidates...)
	sort.SliceStable(out, func(i, j int) bool { return out[i].Weight > out[j].Weight })
	if budget < 0 {
		budget = 0
	}
	if len(out) > budget {
		out = out[:budget]
	}
	return out
}

// --- Philosopher ---

type listener struct {
	id uint64
	fn func(Event)
}

// Philosopher holds a system and what was asked of it. Safe for use from several goroutines.
type Philosopher struct {
	mu          sync.Mutex
	depth       int
	budget      int
	system      *System
	questions   []Question
	simulations []Simulation
	proposals   []Proposal
	listeners   map[string][]listener
	nextID      uint64
	counter     int
}

// New creates a Philosopher.
func New(opts ...Option) *Philosopher {
	p := &Philosopher{depth: 5, budget: 10, listeners: map[string][]listener{}}
	for _, opt := range opts {
		opt(p)
	}
	return p
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (p *Philosopher) emit(e Event) {
	e.Time = time.Now()
	p.mu.Lock()
	fns := append([]listener(nil), p.listeners[e.Type]...)
	p.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (p *Philosopher) On(event string, fn func(Event)) func() {
	p.mu.Lock()
	p.nextID++
	id := p.nextID
	p.listeners[event] = append(p.listeners[event], listener{id, fn})
	p.mu.Unlock()
	return func() {
		p.mu.Lock()
		defer p.mu.Unlock()
		ls := p.listeners[event]
		for i, l := range ls {
			if l.id == id {
				p.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

func copyStrings(xs []string) []string { return append([]string{}, xs...) }

func copySimulation(s Simulation) Simulation {
	s.Affected = copyStrings(s.Affected)
	s.DependsOn = copyStrings(s.DependsOn)
	s.Rules = copyStrings(s.Rules)
	return s
}

func copyProposal(p Proposal) Proposal {
	p.Changes = append([]Change{}, p.Changes...)
	sims := make([]Simulation, len(p.Simulations))
	for i, s := range p.Simulations {
		sims[i] = copySimulation(s)
	}
	p.Simulations = sims
	return p
}

// LoadSystem loads a system description; it replaces the one before. The
// philosopher keeps its own copy. It gives ErrBadSystem (wrapped), and changes
// nothing, when the system or a primitive has no name, two primitives have
// one name, or a level is below 0.
func (p *Philosopher) LoadSystem(sys System) error {
	if strings.TrimSpace(sys.Name) == "" {
		return fmt.Errorf("%w: system name must not be empty", ErrBadSystem)
	}
	loaded := System{Name: sys.Name, Primitives: []Primitive{}, Rules: []Rule{}}
	seen := map[string]bool{}
	for _, q := range sys.Primitives {
		if strings.TrimSpace(q.Name) == "" {
			return fmt.Errorf("%w: primitive name must not be empty", ErrBadSystem)
		}
		if seen[q.Name] {
			return fmt.Errorf("%w: primitive %s is in the system twice", ErrBadSystem, q.Name)
		}
		if q.Level < 0 {
			return fmt.Errorf("%w: level of %s must be 0 or more", ErrBadSystem, q.Name)
		}
		seen[q.Name] = true
		q.DependsOn = copyStrings(q.DependsOn)
		q.Tags = copyStrings(q.Tags)
		loaded.Primitives = append(loaded.Primitives, q)
	}
	for _, r := range sys.Rules {
		r.AppliesTo = copyStrings(r.AppliesTo)
		loaded.Rules = append(loaded.Rules, r)
	}
	p.mu.Lock()
	p.system = &loaded
	p.mu.Unlock()
	p.emit(Event{Type: "system:loaded", System: loaded.Name})
	return nil
}

// find gives the primitive of that name. Called with the lock held.
func (p *Philosopher) find(name string) (Primitive, error) {
	if p.system == nil {
		return Primitive{}, ErrNoSystem
	}
	for _, q := range p.system.Primitives {
		if q.Name == name {
			return q, nil
		}
	}
	return Primitive{}, fmt.Errorf("%w: %s", ErrNotFound, name)
}

func (p *Philosopher) removal(target Primitive) Simulation {
	layers := CascadeLayers(p.system.Primitives, target.Name, p.depth)
	affected := []string{}
	for _, layer := range layers {
		affected = append(affected, layer...)
	}
	total := len(p.system.Primitives)
	direct := 0
	if len(layers) > 0 {
		direct = len(layers[0])
	}
	return Simulation{
		Kind:               Removal,
		Target:             target.Name,
		Affected:           affected,
		Impact:             ImpactLevel(len(affected), total),
		Description:        fmt.Sprintf("Removing %s affects %d/%d primitives", target.Name, len(affected), total),
		CascadeDepth:       len(layers),
		BrokenDependencies: direct,
	}
}

func (p *Philosopher) merge(a, b Primitive) Simulation {
	affected := []string{}
	for _, q := range p.system.Primitives {
		if q.Name != a.Name && q.Name != b.Name && (has(q.DependsOn, a.Name) || has(q.DependsOn, b.Name)) {
			affected = append(affected, q.Name)
		}
	}
	deps := []string{}
	for _, d := range distinct(append(copyStrings(a.DependsOn), b.DependsOn...)) {
		if d != a.Name && d != b.Name {
			deps = append(deps, d)
		}
	}
	eliminated := 0
	if has(a.DependsOn, b.Name) {
		eliminated++
	}
	if has(b.DependsOn, a.Name) {
		eliminated++
	}
	total := len(p.system.Primitives)
	return Simulation{
		Kind:                   Merge,
		Target:                 a.Name,
		Other:                  b.Name,
		Affected:               affected,
		Impact:                 ImpactLevel(len(affected), total),
		Description:            fmt.Sprintf("Merging %s and %s: %d/%d primitives refer to them", a.Name, b.Name, len(affected), total),
		MergedName:             a.Name + "-" + b.Name,
		DependsOn:              deps,
		EliminatedDependencies: eliminated,
	}
}

func (p *Philosopher) restructure(target Primitive, toLevel int) Simulation {
	affected := []string{}
	for _, q := range p.system.Primitives {
		if q.Name == target.Name {
			continue
		}
		if (has(target.DependsOn, q.Name) && q.Level >= toLevel) || (has(q.DependsOn, target.Name) && q.Level <= toLevel) {
			affected = append(affected, q.Name)
		}
	}
	impact := None
	if len(affected) > 0 {
		impact = High
	} else if toLevel != target.Level {
		impact = Low
	}
	rules := []string{}
	for _, r := range p.system.Rules {
		if has(r.AppliesTo, target.Name) {
			rules = append(rules, r.Name)
		}
	}
	return Simulation{
		Kind:        Restructure,
		Target:      target.Name,
		Affected:    affected,
		Impact:      impact,
		Description: fmt.Sprintf("Moving %s from level %d to level %d breaks the level order with %d primitives", target.Name, target.Level, toLevel, len(affected)),
		FromLevel:   target.Level,
		ToLevel:     toLevel,
		Rules:       rules,
	}
}

// simulate works out one change without keeping it. Called with the lock held.
func (p *Philosopher) simulate(c Change) (Simulation, error) {
	if p.system == nil {
		return Simulation{}, ErrNoSystem
	}
	switch c.Kind {
	case Removal:
		t, err := p.find(c.Target)
		if err != nil {
			return Simulation{}, err
		}
		return p.removal(t), nil
	case Merge:
		a, err := p.find(c.Target)
		if err != nil {
			return Simulation{}, err
		}
		b, err := p.find(c.Other)
		if err != nil {
			return Simulation{}, err
		}
		if a.Name == b.Name {
			return Simulation{}, fmt.Errorf("%w: a primitive cannot be merged with itself", ErrBadChange)
		}
		return p.merge(a, b), nil
	case Restructure:
		t, err := p.find(c.Target)
		if err != nil {
			return Simulation{}, err
		}
		if c.ToLevel < 0 {
			return Simulation{}, fmt.Errorf("%w: level must be 0 or more", ErrBadChange)
		}
		return p.restructure(t, c.ToLevel), nil
	}
	return Simulation{}, fmt.Errorf("%w: unknown kind %q", ErrBadChange, c.Kind)
}

func (p *Philosopher) run(c Change) (Simulation, error) {
	p.mu.Lock()
	sim, err := p.simulate(c)
	if err == nil {
		p.simulations = append(p.simulations, sim)
	}
	p.mu.Unlock()
	if err != nil {
		return Simulation{}, err
	}
	told := copySimulation(sim)
	p.emit(Event{Type: "simulation:complete", Simulation: &told})
	return copySimulation(sim), nil
}

// SimulateRemoval says what removing a primitive would do: every primitive
// that rests on it, within the depth, nearest first. ErrNoSystem or
// ErrNotFound (wrapped) when it cannot.
func (p *Philosopher) SimulateRemoval(name string) (Simulation, error) {
	return p.run(Change{Kind: Removal, Target: name})
}

// SimulateMerge says what merging two primitives into one would do: what the
// merged one depends on, and the primitives that refer to one of the two.
// ErrBadChange (wrapped) when the two are the same.
func (p *Philosopher) SimulateMerge(a, b string) (Simulation, error) {
	return p.run(Change{Kind: Merge, Target: a, Other: b})
}

// SimulateRestructure says what moving a primitive to another level would do:
// the dependencies that would be at its level or above, and the dependents
// that would be at its level or below. ErrBadChange (wrapped) when the level
// is below 0.
func (p *Philosopher) SimulateRestructure(name string, toLevel int) (Simulation, error) {
	return p.run(Change{Kind: Restructure, Target: name, ToLevel: toLevel})
}

// GenerateQuestions asks the questions that weigh most: at most the budget,
// heaviest first. They replace the questions of the call before.
func (p *Philosopher) GenerateQuestions() ([]Question, error) {
	p.mu.Lock()
	if p.system == nil {
		p.mu.Unlock()
		return nil, ErrNoSystem
	}
	asked := RankQuestions(CandidateQuestions(*p.system, p.depth), p.budget)
	p.questions = append([]Question{}, asked...)
	p.mu.Unlock()
	for i := range asked {
		q := asked[i]
		p.emit(Event{Type: "question:generated", Question: &q})
	}
	return asked, nil
}

// Propose makes a proposal from changes. Each change is simulated on the
// system as it is loaded (not one after the other), the proposal's impact is
// the worst of them, and it recommends to proceed on none or low, to defer on
// medium, to reject on high or critical. When the title is empty, there is no
// change, or a change is not valid, it gives an error and nothing is
// simulated or kept.
func (p *Philosopher) Propose(title string, changes []Change) (Proposal, error) {
	p.mu.Lock()
	if p.system == nil {
		p.mu.Unlock()
		return Proposal{}, ErrNoSystem
	}
	if strings.TrimSpace(title) == "" {
		p.mu.Unlock()
		return Proposal{}, fmt.Errorf("%w: proposal title must not be empty", ErrBadChange)
	}
	if len(changes) == 0 {
		p.mu.Unlock()
		return Proposal{}, fmt.Errorf("%w: a proposal needs at least one change", ErrBadChange)
	}
	sims := make([]Simulation, 0, len(changes))
	is := make([]Impact, 0, len(changes))
	for _, c := range changes { // every change is checked and worked out before anything is kept
		sim, err := p.simulate(c)
		if err != nil {
			p.mu.Unlock()
			return Proposal{}, err
		}
		sims = append(sims, sim)
		is = append(is, sim.Impact)
	}
	p.simulations = append(p.simulations, sims...)
	impact := WorstImpact(is)
	p.counter++
	prop := Proposal{
		ID:             fmt.Sprintf("proposal-%d", p.counter),
		Title:          title,
		Changes:        append([]Change{}, changes...),
		Simulations:    sims,
		Impact:         impact,
		Recommendation: Recommend(impact),
		Description:    fmt.Sprintf("%d changes, worst impact %s", len(sims), impact),
		CreatedAt:      time.Now(),
	}
	p.proposals = append(p.proposals, prop)
	p.mu.Unlock()
	for _, s := range sims {
		told := copySimulation(s)
		p.emit(Event{Type: "simulation:complete", Simulation: &told})
	}
	told := copyProposal(prop)
	p.emit(Event{Type: "proposal:created", Proposal: &told})
	return copyProposal(prop), nil
}

// Questions gives the questions of the last GenerateQuestions.
func (p *Philosopher) Questions() []Question {
	p.mu.Lock()
	defer p.mu.Unlock()
	return append([]Question{}, p.questions...)
}

// Simulations gives every simulation run, oldest first, as copies.
func (p *Philosopher) Simulations() []Simulation {
	p.mu.Lock()
	defer p.mu.Unlock()
	out := make([]Simulation, len(p.simulations))
	for i, s := range p.simulations {
		out[i] = copySimulation(s)
	}
	return out
}

// Proposals gives every proposal, oldest first, as copies.
func (p *Philosopher) Proposals() []Proposal {
	p.mu.Lock()
	defer p.mu.Unlock()
	out := make([]Proposal, len(p.proposals))
	for i, q := range p.proposals {
		out[i] = copyProposal(q)
	}
	return out
}

// Status gives the counts.
func (p *Philosopher) Status() Status {
	p.mu.Lock()
	defer p.mu.Unlock()
	s := Status{Questions: len(p.questions), Simulations: len(p.simulations), Proposals: len(p.proposals)}
	if p.system != nil {
		s.Loaded = true
		s.SystemName = p.system.Name
		s.Primitives = len(p.system.Primitives)
		s.Rules = len(p.system.Rules)
	}
	return s
}

// Destroy forgets the system, the questions, the simulations, the proposals
// and the listeners.
func (p *Philosopher) Destroy() {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.system = nil
	p.questions = nil
	p.simulations = nil
	p.proposals = nil
	p.listeners = map[string][]listener{}
}
