// The Go middleware on the cases of scripts/middleware_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"

	mw "github.com/jmartinmatias/uncode.it/implementations/go/level-3/middleware"
)

type kase struct {
	Input  int      `json:"input"`
	Layers []string `json:"layers"`
}

func layer(k int, plan string, marks *[]string) mw.Func[int, int] {
	return func(ctx context.Context, x int, next mw.Handler[int, int]) (int, error) {
		*marks = append(*marks, fmt.Sprintf("e%d", k))
		switch plan[0] {
		case 'p':
			ab := strings.Split(plan[1:], ",")
			a, _ := strconv.Atoi(ab[0])
			b, _ := strconv.Atoi(ab[1])
			y, err := next(ctx, x+a)
			if err != nil {
				return 0, err
			}
			*marks = append(*marks, fmt.Sprintf("l%d", k))
			return y + b, nil
		case 's':
			v, _ := strconv.Atoi(plan[1:])
			*marks = append(*marks, fmt.Sprintf("l%d", k))
			return v, nil
		case 'f':
			return 0, errors.New("failed before")
		default:
			a, _ := strconv.Atoi(plan[1:])
			next(ctx, x+a)
			return 0, errors.New("failed after")
		}
	}
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		marks := []string{}
		chain := mw.New(func(ctx context.Context, x int) (int, error) { return x, nil })
		for k, p := range c.Layers {
			chain = chain.Use(layer(k, p, &marks))
		}
		v, err := chain.Run(c.Input)
		said := fmt.Sprintf("v%d", v)
		if err != nil {
			said = "err"
		}
		out = append(out, said+"/"+strings.Join(marks, ","))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
