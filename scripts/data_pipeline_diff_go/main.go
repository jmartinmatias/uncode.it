// The Go data-pipeline on the cases of scripts/data_pipeline_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"

	dp "github.com/jmartinmatias/uncode.it/implementations/go/level-4/data-pipeline"
)

type kase struct {
	Policy  string   `json:"policy"`
	Dedup   bool     `json:"dedup"`
	LoadMod int      `json:"loadMod"`
	Stages  []string `json:"stages"`
	Records []int    `json:"records"`
}

func stage(s string) dp.StageConfig {
	k, n := s[0], 0
	n, _ = strconv.Atoi(s[1:])
	return dp.StageConfig{Name: s, Fn: func(ctx context.Context, r dp.Record) (dp.Record, error) {
		v := r.Data.(int)
		switch k {
		case 'a':
			r.Data = v + n
		case 'k':
			if v%n == 0 {
				return r, dp.ErrDrop
			}
		default:
			if v%n == 0 {
				return r, errors.New("fail")
			}
		}
		return r, nil
	}}
}

func join(xs []int) string {
	s := make([]string, len(xs))
	for i, x := range xs {
		s[i] = strconv.Itoa(x)
	}
	return strings.Join(s, ",")
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		var mu sync.Mutex
		var loaded []int
		src := func(ctx context.Context, ch chan<- dp.Record) error {
			for _, r := range c.Records {
				ch <- dp.Record{ID: strconv.Itoa(r), Data: r}
			}
			return nil
		}
		dest := func(ctx context.Context, r dp.Record) error {
			v := r.Data.(int)
			if v%c.LoadMod == 0 {
				return errors.New("load")
			}
			mu.Lock()
			loaded = append(loaded, v)
			mu.Unlock()
			return nil
		}
		policy := map[string]dp.ErrorPolicy{"stop": dp.PolicyStop, "skip": dp.PolicySkip, "dead": dp.PolicyDeadLetter}[c.Policy]
		stages := make([]dp.StageConfig, len(c.Stages))
		for i, s := range c.Stages {
			stages[i] = stage(s)
		}
		p := dp.New(src, stages, dest, dp.WithErrorPolicy(policy), dp.WithDeduplication(c.Dedup))
		done := make(chan struct{})
		p.On("pipeline:complete", func(any) { close(done) })
		if err := p.Start(context.Background()); err != nil {
			panic(err)
		}
		select {
		case <-done:
		case <-time.After(10 * time.Second):
			panic("the run did not end")
		}
		st := p.Status()
		var dead []int
		for _, r := range p.DeadLetters() {
			id, _ := strconv.Atoi(r.ID)
			dead = append(dead, id)
		}
		sort.Ints(dead)
		mu.Lock()
		out = append(out, fmt.Sprintf("%s | %s | %d %d %d", join(loaded), join(dead), st.Processed, st.Failed, st.Skipped))
		mu.Unlock()
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
