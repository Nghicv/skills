package notes_test

import (
	"bytes"
	"testing"

	"__GO_MODULE__/internal/notes"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func execute(t *testing.T, service *notes.Service, args ...string) (string, error) {
	t.Helper()
	cmd := notes.NewCommand(service)
	var out bytes.Buffer
	cmd.SetOut(&out)
	cmd.SetErr(&out)
	cmd.SetArgs(args)
	err := cmd.ExecuteContext(t.Context())
	return out.String(), err
}

func TestNotesAddPrintsID(t *testing.T) {
	service := fixedService(notes.NewMemoryStore(), "n1")

	out, err := execute(t, service, "add", "Buy", "milk")

	require.NoError(t, err)
	assert.Equal(t, "n1\n", out)
}

func TestNotesListPrintsNewestFirst(t *testing.T) {
	service := fixedService(notes.NewMemoryStore(), "n1", "n2")
	_, _ = service.Add(t.Context(), "first")
	_, _ = service.Add(t.Context(), "second")

	out, err := execute(t, service, "list")

	require.NoError(t, err)
	assert.Equal(t, "n2\tsecond\nn1\tfirst\n", out)
}

func TestNotesRmUnknownIdFails(t *testing.T) {
	service := fixedService(notes.NewMemoryStore())

	_, err := execute(t, service, "rm", "missing")

	assert.ErrorIs(t, err, notes.ErrNotFound)
}
