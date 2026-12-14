// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "DesignSystem",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: [
        .library(name: "DesignSystem", targets: ["DesignSystem"])
    ],
    dependencies: [
        .package(path: "../Core")
    ],
    targets: [
        .target(name: "DesignSystem", dependencies: [.product(name: "Core", package: "Core")])
    ]
)
