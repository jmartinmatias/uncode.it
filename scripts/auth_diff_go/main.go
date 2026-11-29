// The Go auth system on the cases of scripts/auth_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"time"

	auth "github.com/jmartinmatias/uncode.it/implementations/go/level-4/auth-system"
)

type kase struct {
	TTL   int                 `json:"ttl"`
	Max   int                 `json:"max"`
	Lock  int                 `json:"lock"`
	Empty int                 `json:"empty"`
	Ops   [][]json.RawMessage `json:"ops"`
}

func num(m json.RawMessage) int    { var n int; json.Unmarshal(m, &n); return n }
func str(m json.RawMessage) string { var s string; json.Unmarshal(m, &s); return s }
func boo(m json.RawMessage) bool   { var b bool; json.Unmarshal(m, &b); return b }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		clock := time.Unix(0, 0)
		perms := map[string][]string{"admin": {"*"}, "user": {"read"}}
		if c.Empty == 1 {
			perms = map[string][]string{}
		}
		a := auth.New(auth.WithUsers(map[string]auth.UserInfo{"u0": {Secret: "pw", Roles: []string{"admin"}}, "u1": {Secret: "pw", Roles: []string{"user"}}}),
			auth.WithPermissions(perms), auth.WithSessionTTL(time.Duration(c.TTL)*time.Second),
			auth.WithLockout(c.Max, time.Duration(c.Lock)*time.Second), auth.WithPasswordIterations(1), auth.WithClock(func() time.Time { return clock }))
		var sessions []*auth.Session
		said := []string{}
		at := func(s int) { clock = time.Unix(int64(s), 0) }
		for _, op := range c.Ops {
			switch str(op[0]) {
			case "l":
				at(num(op[3]))
				pw := "nope"
				if boo(op[2]) {
					pw = "pw"
				}
				s, err := a.Authenticate(context.Background(), auth.Credentials{Type: "basic", UserID: fmt.Sprintf("u%d", num(op[1])), Secret: pw})
				switch {
				case err == nil:
					sessions = append(sessions, s)
					said = append(said, "ok")
				case errors.Is(err, auth.ErrLockedOut):
					said = append(said, "locked")
				default:
					said = append(said, "bad")
				}
			case "r":
				if k := num(op[1]); k < len(sessions) {
					a.Revoke(sessions[k].ID)
				}
				said = append(said, "-")
			case "f":
				at(num(op[2]))
				if k := num(op[1]); k < len(sessions) {
					if s, err := a.Refresh(context.Background(), sessions[k]); err == nil {
						sessions = append(sessions, s)
						said = append(said, "ok")
						continue
					}
				}
				said = append(said, "no")
			default:
				at(num(op[3]))
				k := num(op[1])
				if k < len(sessions) && a.Authorize(sessions[k], str(op[2])) == nil {
					said = append(said, "1")
				} else {
					said = append(said, "0")
				}
			}
		}
		out = append(out, strings.Join(said, " "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
