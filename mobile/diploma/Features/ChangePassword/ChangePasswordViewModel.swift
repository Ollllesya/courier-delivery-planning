import Foundation
import Observation

struct PasswordRuleRow: Identifiable, Equatable {
    let id: Int
    let title: String
    let isSatisfied: Bool
}

@MainActor
@Observable
final class ChangePasswordViewModel {
    enum Mode: Equatable {
        case firstLogin
        case profile
    }

    let mode: Mode

    var currentPassword = ""
    var newPassword = ""
    var confirmation = ""
    var isPasswordVisible = false

    private(set) var isLoading = false
    private(set) var errorMessage: String?
    private(set) var successCount = 0

    private let sessionStore: SessionStore

    init(mode: Mode, sessionStore: SessionStore) {
        self.mode = mode
        self.sessionStore = sessionStore
    }

    var title: String {
        switch mode {
        case .firstLogin: String(localized: "Придумайте пароль")
        case .profile: String(localized: "Змінити пароль")
        }
    }

    var explanation: String {
        switch mode {
        case .firstLogin:
            String(localized: "Це ваш перший вхід. Замініть тимчасовий пароль від диспетчера на власний")
        case .profile:
            String(localized: "Введіть поточний пароль і придумайте новий")
        }
    }

    var needsCurrentPassword: Bool { mode == .profile }

    var rules: [PasswordRuleRow] {
        let result = PasswordRules.evaluate(password: newPassword, confirmation: confirmation)
        return [
            PasswordRuleRow(id: 0, title: String(localized: "Щонайменше 8 символів"), isSatisfied: result.hasMinimumLength),
            PasswordRuleRow(id: 1, title: String(localized: "Є літера і цифра"), isSatisfied: result.hasLetterAndDigit),
            PasswordRuleRow(id: 2, title: String(localized: "Паролі збігаються"), isSatisfied: result.matchesConfirmation),
        ]
    }

    var isSaveEnabled: Bool {
        let rulesPassed = PasswordRules.evaluate(password: newPassword, confirmation: confirmation).isSatisfied
        let currentFilled = !needsCurrentPassword || !currentPassword.isEmpty
        return rulesPassed && currentFilled && !isLoading
    }

    func didTapTogglePasswordVisibility() {
        isPasswordVisible.toggle()
    }

    func didTapSave() {
        guard isSaveEnabled else { return }
        isLoading = true
        errorMessage = nil
        Task { await save() }
    }

    func didTapLogout() {
        sessionStore.logout()
    }

    private func save() async {
        defer { isLoading = false }
        do {
            switch mode {
            case .firstLogin:
                try await sessionStore.completeFirstLogin(newPassword: newPassword)
            case .profile:
                try await sessionStore.changePassword(current: currentPassword, new: newPassword)
            }
            successCount += 1
        } catch is CancellationError {
            return
        } catch {
            errorMessage = AppError.from(error).localizedDescription
        }
    }
}
