import SwiftUI
import UIKit

enum AppFont {
    private static let displayFamily = "Unbounded"
    private static let textFamily = "Manrope"

    private static func isAvailable(_ family: String) -> Bool {
        !UIFont.fontNames(forFamilyName: family).isEmpty
    }

    static func display(_ size: CGFloat, weight: Font.Weight = .bold, relativeTo style: Font.TextStyle = .title) -> Font {
        isAvailable(displayFamily)
            ? .custom(displayFamily, size: size, relativeTo: style).weight(weight)
            : .system(size: size, weight: weight, design: .rounded)
    }

    static func text(_ size: CGFloat, weight: Font.Weight = .regular, relativeTo style: Font.TextStyle = .body) -> Font {
        isAvailable(textFamily)
            ? .custom(textFamily, size: size, relativeTo: style).weight(weight)
            : .system(size: size, weight: weight)
    }

    static var largeTitle: Font { display(30, relativeTo: .largeTitle) }
    static var title: Font { display(26, relativeTo: .title) }
    static var title2: Font { display(21, relativeTo: .title2) }
    static var title3: Font { display(18, weight: .medium, relativeTo: .title3) }
    static var headline: Font { text(16, weight: .bold, relativeTo: .headline) }
    static var body: Font { text(16, relativeTo: .body) }
    static var subheadline: Font { text(14, weight: .medium, relativeTo: .subheadline) }
    static var footnote: Font { text(13, weight: .medium, relativeTo: .footnote) }
    static var caption: Font { text(12, weight: .medium, relativeTo: .caption) }
}
