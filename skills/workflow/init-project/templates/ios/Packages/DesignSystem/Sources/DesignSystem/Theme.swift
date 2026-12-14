import SwiftUI

public enum Theme {
    public enum Spacing {
        public static let small: CGFloat = 8
        public static let medium: CGFloat = 16
        public static let large: CGFloat = 24
    }

    public enum Palette {
        public static let accent = Color.accentColor
        public static let secondaryText = Color.secondary
        public static let destructive = Color.red
    }
}
