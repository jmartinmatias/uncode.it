// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package notificationsystem

import (
	"context"
	"testing"
)

func TestSweepUnsubscribeRemovesOnlyItsListener(t *testing.T) {
	ns := New()
	ns.RegisterTemplate("t", TemplateConfig{Subject: "s", Body: "b"})
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error { return nil })
	var a, b int
	ns.On("sent", func(any) { a++ })
	unsubB := ns.On("sent", func(any) { b++ })
	unsubB()
	if _, err := ns.Send(context.Background(), Notification{To: []string{"u"}, Template: "t"}); err != nil {
		t.Fatal(err)
	}
	if a != 1 || b != 0 {
		t.Fatalf("a heard the sending, b did not: a=%d b=%d", a, b)
	}
}
