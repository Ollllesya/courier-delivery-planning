import Foundation

struct PasswordRuleResult: Equatable, Sendable {
    let hasMinimumLength: Bool
    let hasLetterAndDigit: Bool
    let matchesConfirmation: Bool

    var isSatisfied: Bool { hasMinimumLength && hasLetterAndDigit && matchesConfirmation }
}

enum PasswordRules {
    static let minimumLength = 8
    static let maximumLength = 64

    static func evaluate(password: String, confirmation: String) -> PasswordRuleResult {
        let hasLetter = password.contains(where: \.isLetter)
        let hasDigit = password.contains(where: \.isNumber)
        return PasswordRuleResult(
            hasMinimumLength: password.count >= minimumLength && password.count <= maximumLength,
            hasLetterAndDigit: hasLetter && hasDigit,
            matchesConfirmation: !password.isEmpty && password == confirmation
        )
    }
}
