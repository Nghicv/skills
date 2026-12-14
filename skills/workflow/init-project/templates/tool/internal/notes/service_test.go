package notes_test

import (
	"testing"
	"time"

	"__GO_MODULE__/internal/notes"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

var day = time.Date(2026, 1, 2, 3, 4, 5, 0, time.UTC)

func fixedService(store notes.Store, ids ...string) *notes.Service {
	ticks, issued := 0, 0
	clock := func() time.Time {
		at := day.Add(time.Duration(ticks) * time.Hour)
		ticks++
		return at
	}
	nextID := func() string {
		id := ids[issued]
		issued++
		return id
	}
	return notes.NewService(store, clock, nextID)
}

func TestServiceAddAssignsIdAndTime(t *testing.T) {
	service := fixedService(notes.NewMemoryStore(), "n1")

	note, err := service.Add(t.Context(), "  Buy milk ")

	require.NoError(t, err)
	assert.Equal(t, notes.Note{ID: "n1", Text: "Buy milk", CreatedAt: day}, note)
}

func TestServiceAddRejectsBlankText(t *testing.T) {
	service := fixedService(notes.NewMemoryStore(), "n1")

	_, err := service.Add(t.Context(), "   ")

	assert.ErrorIs(t, err, notes.ErrEmptyText)
}

func TestServiceListReturnsNewestFirst(t *testing.T) {
	service := fixedService(notes.NewMemoryStore(), "n1", "n2")
	_, _ = service.Add(t.Context(), "first")
	_, _ = service.Add(t.Context(), "second")

	listed, err := service.List(t.Context())

	require.NoError(t, err)
	assert.Equal(t, []string{"second", "first"}, []string{listed[0].Text, listed[1].Text})
}

func TestServiceDeleteUnknownIdReturnsErrNotFound(t *testing.T) {
	service := fixedService(notes.NewMemoryStore())

	err := service.Delete(t.Context(), "missing")

	assert.ErrorIs(t, err, notes.ErrNotFound)
}
