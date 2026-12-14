package notes

import (
	"context"
	"fmt"
	"slices"
	"strings"
	"time"
)

type Service struct {
	store Store
	now   func() time.Time
	newID func() string
}

func NewService(store Store, now func() time.Time, newID func() string) *Service {
	return &Service{store: store, now: now, newID: newID}
}

func (s *Service) Add(ctx context.Context, text string) (Note, error) {
	text = strings.TrimSpace(text)
	if text == "" {
		return Note{}, ErrEmptyText
	}
	note := Note{ID: s.newID(), Text: text, CreatedAt: s.now()}
	if err := s.store.Add(ctx, note); err != nil {
		return Note{}, fmt.Errorf("add note: %w", err)
	}
	return note, nil
}

func (s *Service) List(ctx context.Context) ([]Note, error) {
	all, err := s.store.List(ctx)
	if err != nil {
		return nil, fmt.Errorf("list notes: %w", err)
	}
	slices.SortStableFunc(all, func(a, b Note) int { return b.CreatedAt.Compare(a.CreatedAt) })
	return all, nil
}

func (s *Service) Delete(ctx context.Context, id string) error {
	if err := s.store.Delete(ctx, id); err != nil {
		return fmt.Errorf("delete note %s: %w", id, err)
	}
	return nil
}
