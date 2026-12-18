import Foundation

enum PhoneFormatter {
    static let countryCode = "380"
    static let requiredDigitCount = 12

    static func digits(from text: String) -> String {
        text.filter(\.isASCIINumber)
    }

    static func normalizedDigits(from text: String) -> String {
        var digits = digits(from: text)
        if digits.isEmpty { return "" }
        if !digits.hasPrefix(countryCode), !countryCode.hasPrefix(digits) {
            digits = digits.hasPrefix("0") ? "38" + digits : countryCode + digits
        }
        return String(digits.prefix(requiredDigitCount))
    }

    static func format(_ text: String) -> String {
        let digits = normalizedDigits(from: text)
        guard !digits.isEmpty else { return "" }
        let groups = [3, 2, 3, 2, 2]
        var parts: [String] = []
        var index = digits.startIndex
        for size in groups where index < digits.endIndex {
            let end = digits.index(index, offsetBy: size, limitedBy: digits.endIndex) ?? digits.endIndex
            parts.append(String(digits[index..<end]))
            index = end
        }
        return "+" + parts.joined(separator: " ")
    }

    static func isComplete(_ text: String) -> Bool {
        let digits = normalizedDigits(from: text)
        return digits.count == requiredDigitCount && digits.hasPrefix(countryCode)
    }
}

private extension Character {
    var isASCIINumber: Bool { ("0"..."9").contains(self) }
}
