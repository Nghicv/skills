---
paths:
  - "ios/**"
---

You are editing the iOS app in `ios/`. Read `ios/AGENTS.md` first. New features follow
`ios/docs/ADDING_A_FEATURE.md`: copy `ios/Packages/Features/Notes`. Logic targets never import SwiftUI, a feature
reaches another feature only through its `<Feature>Interface` target, and `ios/App/AppComposition.swift` is the only
place that wires features together.
