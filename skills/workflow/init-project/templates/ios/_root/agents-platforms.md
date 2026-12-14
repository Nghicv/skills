- `ios/`: iOS app (SwiftUI, Swift 6.4, iOS 18+), one local Swift package per feature. Ships through TestFlight and
  the App Store. Lint `swiftlint lint --strict` and `swift format lint --strict -r App AppUITests Packages`, test
  `swift test --package-path Packages/<package>` and `scripts/test-app.sh` on a Mac (inside the folder). Rules:
  `ios/AGENTS.md`.
