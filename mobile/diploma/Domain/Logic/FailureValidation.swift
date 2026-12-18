import Foundation

enum FailureValidation {
    static let maxCommentLength = 200

    static func isValid(reason: FailureReason?, comment: String) -> Bool {
        guard let reason else { return false }
        let trimmed = comment.trimmingCharacters(in: .whitespacesAndNewlines)
        guard comment.count <= maxCommentLength else { return false }
        return reason != .other || !trimmed.isEmpty
    }
}
