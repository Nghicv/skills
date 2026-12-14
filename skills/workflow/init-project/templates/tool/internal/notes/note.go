package notes

import (
	"errors"
	"time"
)

var (
	ErrNotFound  = errors.New("note not found")
	ErrEmptyText = errors.New("note text is empty")
)

type Note struct {
	ID        string    `json:"id"`
	Text      string    `json:"text"`
	CreatedAt time.Time `json:"createdAt"`
}
