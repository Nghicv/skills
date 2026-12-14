// swift-tools-version: 6.4
import PackageDescription

var products: [Product] = [
    .library(name: "NotesInterface", targets: ["NotesInterface"]),
    .library(name: "Notes", targets: ["Notes"]),
    .library(name: "NotesTesting", targets: ["NotesTesting"]),
]

var dependencies: [Package.Dependency] = [
    .package(path: "../../Core")
]

var targets: [Target] = [
    .target(
        name: "NotesInterface",
        dependencies: [.product(name: "Core", package: "Core")]
    ),
    .target(
        name: "Notes",
        dependencies: ["NotesInterface", .product(name: "Core", package: "Core")]
    ),
    .target(
        name: "NotesTesting",
        dependencies: ["NotesInterface", .product(name: "CoreTesting", package: "Core")]
    ),
    .testTarget(
        name: "NotesTests",
        dependencies: ["Notes", "NotesTesting", .product(name: "CoreTesting", package: "Core")]
    ),
]

#if canImport(SwiftUI)
    dependencies.append(.package(path: "../../DesignSystem"))
    products.append(.library(name: "NotesUI", targets: ["NotesUI"]))
    targets += [
        .target(
            name: "NotesUI",
            dependencies: ["Notes", "NotesInterface", .product(name: "DesignSystem", package: "DesignSystem")]
        ),
        .testTarget(
            name: "NotesUITests",
            dependencies: ["NotesUI", "Notes", "NotesTesting"]
        ),
    ]
#endif

let package = Package(
    name: "Notes",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: products,
    dependencies: dependencies,
    targets: targets
)
