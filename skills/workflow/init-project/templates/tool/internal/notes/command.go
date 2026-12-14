package notes

import (
	"fmt"
	"strings"

	"github.com/spf13/cobra"
)

func NewCommand(service *Service) *cobra.Command {
	cmd := &cobra.Command{Use: "notes", Short: "Manage notes"}
	cmd.AddCommand(newAddCommand(service), newListCommand(service), newRemoveCommand(service))
	return cmd
}

func newAddCommand(service *Service) *cobra.Command {
	return &cobra.Command{
		Use:   "add <text>",
		Short: "Add a note",
		Args:  cobra.MinimumNArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			note, err := service.Add(cmd.Context(), strings.Join(args, " "))
			if err != nil {
				return err
			}
			_, err = fmt.Fprintln(cmd.OutOrStdout(), note.ID)
			return err
		},
	}
}

func newListCommand(service *Service) *cobra.Command {
	return &cobra.Command{
		Use:   "list",
		Short: "List notes, newest first",
		Args:  cobra.NoArgs,
		RunE: func(cmd *cobra.Command, _ []string) error {
			all, err := service.List(cmd.Context())
			if err != nil {
				return err
			}
			for _, note := range all {
				if _, err := fmt.Fprintf(cmd.OutOrStdout(), "%s\t%s\n", note.ID, note.Text); err != nil {
					return err
				}
			}
			return nil
		},
	}
}

func newRemoveCommand(service *Service) *cobra.Command {
	return &cobra.Command{
		Use:   "rm <id>",
		Short: "Delete a note",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			return service.Delete(cmd.Context(), args[0])
		},
	}
}
