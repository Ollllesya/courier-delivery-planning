import Foundation

enum DisplayFormatters {
    static let locale = Locale(identifier: "uk_UA")

    static func weight(_ kilograms: Double) -> String {
        let number = kilograms.formatted(.number.precision(.fractionLength(1)).locale(locale))
        return String(localized: "\(number) кг")
    }

    static func dimensions(_ value: Dimensions) -> String {
        String(localized: "\(value.length) × \(value.width) × \(value.height) см")
    }

    static func dayTitle(_ date: Date) -> String {
        let text = date.formatted(.dateTime.weekday(.wide).day().month(.wide).locale(locale))
        return text.prefix(1).uppercased() + text.dropFirst()
    }

    static func initials(of fullName: String) -> String {
        fullName.split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined().uppercased()
    }

    static func firstName(of fullName: String) -> String {
        let words = fullName.split(separator: " ").map(String.init)
        if words.count >= 3 { return words[1] }
        return words.first ?? ""
    }

    static func dayMonth(_ date: Date) -> String {
        date.formatted(.dateTime.day().month(.wide).locale(locale))
    }

    static func timeRange(from start: Date, to end: Date) -> String {
        let style = Date.FormatStyle(date: .omitted, time: .shortened).locale(locale)
        return "\(start.formatted(style))–\(end.formatted(style))"
    }
}
