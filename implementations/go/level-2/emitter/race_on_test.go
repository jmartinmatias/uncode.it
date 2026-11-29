//go:build race

package emitter

// The race detector slows memory copying many times over, so timing checks are skipped under it.
const raceDetector = true
