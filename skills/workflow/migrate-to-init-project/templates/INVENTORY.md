# Migration inventory

Date: <yyyy-mm-dd>. Commit: <sha>.

## Platforms

| Platform | Folder today | Target folder | Build | Lint | Test | Passing today? |
| --- | --- | --- | --- | --- | --- | --- |
| <web> | `./` | `web/` (optional move) | `<cmd>` | `<cmd>` | `<cmd>` | <yes / no: what fails> |

## Path dependencies

Everything that breaks if a folder moves: hosting root directory, CI `paths:` and `working-directory`, fastlane,
Xcode Cloud, Dockerfiles, scripts.

- <file or setting>: <what it points at>

## Structure today

<module or folder tree, two levels>

## Features

| Feature | Where it lives today | Tests | Depends on features | Target place |
| --- | --- | --- | --- | --- |
| <notes> | <paths> | <none / unit / UI> | <list> | <`src/features/notes/`> |

## Size and comments

- Files over 400 lines: <count, the five largest>
- Functions over 60 lines: <count, where known>
- Comments flagged by `comment_hint.py --all`: <count>

## Found on the way, not part of the migration

- <bug or behaviour question, for the owner>
