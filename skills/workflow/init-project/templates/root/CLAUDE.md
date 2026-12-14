@AGENTS.md

Claude Code specifics: a platform's rule in `.claude/rules/` loads by itself when you open its files; do not read
those files directly. Use the `comment-reviewer` agent through the `/no-comments` skill before a PR.
