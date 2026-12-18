import Foundation
import Observation

@MainActor
@Observable
final class LoginViewModel {
    var phone = ""
    var password = ""
    var isPasswordVisible = false

    private(set) var isLoading = false
    private(set) var errorMessage: String?

    private let sessionStore: SessionStore

    init(sessionStore: SessionStore) {
        self.sessionStore = sessionStore
    }

    var isLoginEnabled: Bool {
        PhoneFormatter.isComplete(phone) && !password.isEmpty && !isLoading
    }

    func didChangePhone() {
        let formatted = PhoneFormatter.format(phone)
        if formatted != phone { phone = formatted }
    }

    func didTapTogglePasswordVisibility() {
        isPasswordVisible.toggle()
    }

    func didTapLogin() {
        guard isLoginEnabled else { return }
        isLoading = true
        errorMessage = nil
        Task { await performLogin() }
    }

    private func performLogin() async {
        defer { isLoading = false }
        do {
            try await sessionStore.login(phone: phone, password: password)
        } catch is CancellationError {
            return
        } catch {
            errorMessage = AppError.from(error).localizedDescription
        }
    }
}
