package cli

import (
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"os"
	"path/filepath"
	"time"

	"__GO_MODULE__/internal/notes"
	"github.com/spf13/cobra"
)

type Deps struct {
	Notes *notes.Service
}

func LiveDeps() (Deps, error) {
	dir, err := dataDir()
	if err != nil {
		return Deps{}, err
	}
	store := notes.NewFileStore(filepath.Join(dir, "notes.json"))
	return Deps{Notes: notes.NewService(store, time.Now, randomID)}, nil
}

func NewRootCommand(deps Deps, version string) *cobra.Command {
	root := &cobra.Command{
		Use:           "__TOOL_NAME__",
		Short:         "__APP_NAME__ command line tool",
		Version:       version,
		SilenceUsage:  true,
		SilenceErrors: true,
	}
	root.AddCommand(notes.NewCommand(deps.Notes))
	return root
}

func dataDir() (string, error) {
	if dir := os.Getenv("XDG_DATA_HOME"); dir != "" {
		return filepath.Join(dir, "__TOOL_NAME__"), nil
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return "", fmt.Errorf("find home directory: %w", err)
	}
	return filepath.Join(home, ".local", "share", "__TOOL_NAME__"), nil
}

func randomID() string {
	buf := make([]byte, 4)
	_, _ = rand.Read(buf)
	return hex.EncodeToString(buf)
}
