// Package rolledcross holds one test and no code: a keeper log in several files, with keyed tool
// calls and the steps of a kept machine, written by the Python bricks and continued by the Go
// bricks, and the reverse, must be read the same by both (cross_test.go). It is a module of its
// own because no brick depends on both the toolbox and the kept machine. It needs python3; without
// it the test is skipped.
package rolledcross
