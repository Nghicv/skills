package notes_test

import (
	"path/filepath"
	"testing"

	"__GO_MODULE__/internal/notes"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func TestFileStoreRoundTrip(t *testing.T) {
	path := filepath.Join(t.TempDir(), "nested", "notes.json")
	store := notes.NewFileStore(path)
	note := notes.Note{ID: "n1", Text: "Buy milk", CreatedAt: day}

	require.NoError(t, store.Add(t.Context(), note))
	listed, err := notes.NewFileStore(path).List(t.Context())

	require.NoError(t, err)
	assert.Equal(t, []notes.Note{note}, listed)
}

func TestFileStoreMissingFileIsEmpty(t *testing.T) {
	store := notes.NewFileStore(filepath.Join(t.TempDir(), "none.json"))

	listed, err := store.List(t.Context())

	require.NoError(t, err)
	assert.Empty(t, listed)
}

func TestFileStoreDeleteUnknownIdReturnsErrNotFound(t *testing.T) {
	store := notes.NewFileStore(filepath.Join(t.TempDir(), "notes.json"))

	err := store.Delete(t.Context(), "missing")

	assert.ErrorIs(t, err, notes.ErrNotFound)
}

func TestFileStoreDeleteRemovesOnlyThatNote(t *testing.T) {
	store := notes.NewFileStore(filepath.Join(t.TempDir(), "notes.json"))
	keep := notes.Note{ID: "keep", Text: "a", CreatedAt: day}
	require.NoError(t, store.Add(t.Context(), keep))
	require.NoError(t, store.Add(t.Context(), notes.Note{ID: "drop", Text: "b", CreatedAt: day}))

	require.NoError(t, store.Delete(t.Context(), "drop"))
	listed, err := store.List(t.Context())

	require.NoError(t, err)
	assert.Equal(t, []notes.Note{keep}, listed)
}
