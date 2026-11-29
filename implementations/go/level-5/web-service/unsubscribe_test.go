// Added 29 Nov 2026 (BUGS row 416): an unsubscribe function removed the subscription at the position
// it was added at, so after an earlier one was removed it removed another subscription, or none.
package webservice

import "testing"

func TestUnsubscribeRemovesItsOwnSubscription(t *testing.T) {
	b := newEventBus()
	var a, x, c int
	ua := b.subscribe("e", func(any) { a++ })
	ux := b.subscribe("e", func(any) { x++ })
	b.subscribe("e", func(any) { c++ })
	ua()
	ux()
	ux() // a second call changes nothing
	b.publish("e", nil)
	if a != 0 || x != 0 || c != 1 {
		t.Fatalf("a and x removed, c kept: got a=%d x=%d c=%d", a, x, c)
	}
}
