import Foundation
import Observation

@MainActor
@Observable
final class FailureReasonViewModel: Identifiable {
    let id = UUID()
    let parcelID: Parcel.ID

    var selectedReason: FailureReason?
    var comment = "" {
        didSet {
            if comment.count > FailureValidation.maxCommentLength {
                comment = String(comment.prefix(FailureValidation.maxCommentLength))
            }
        }
    }

    private(set) var isLoading = false
    private(set) var errorMessage: String?

    private let routeStore: RouteStore
    private let onFinish: () -> Void

    init(parcelID: Parcel.ID, routeStore: RouteStore, onFinish: @escaping () -> Void) {
        self.parcelID = parcelID
        self.routeStore = routeStore
        self.onFinish = onFinish
    }

    let reasons = FailureReason.allCases

    var subtitle: String { String(localized: "Посилка \(parcelID)") }

    var isCommentRequired: Bool { selectedReason == .other }

    var isConfirmEnabled: Bool {
        !isLoading && FailureValidation.isValid(reason: selectedReason, comment: comment)
    }

    var commentTitle: String {
        isCommentRequired ? String(localized: "Коментар") : String(localized: "Коментар (необов'язково)")
    }

    var counterText: String { "\(comment.count)/\(FailureValidation.maxCommentLength)" }

    func didSelect(_ reason: FailureReason) {
        selectedReason = reason
    }

    func didTapCancel() {
        guard !isLoading else { return }
        onFinish()
    }

    func didTapConfirm() {
        guard isConfirmEnabled else { return }
        isLoading = true
        errorMessage = nil
        Task { await submit() }
    }

    private func submit() async {
        defer { isLoading = false }
        let trimmed = comment.trimmingCharacters(in: .whitespacesAndNewlines)
        do {
            try await routeStore.updateStatus(
                parcelID: parcelID,
                to: .failed,
                reason: selectedReason,
                comment: trimmed.isEmpty ? nil : trimmed
            )
            onFinish()
        } catch is CancellationError {
            return
        } catch {
            errorMessage = AppError.from(error).localizedDescription
        }
    }
}
