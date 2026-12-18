import Foundation
import OSLog
import Observation

struct PendingPasswordChange: Sendable, Equatable {
    let session: AuthSession
    let temporaryPassword: String
}

@MainActor
@Observable
final class SessionStore {
    private(set) var session: AuthSession?
    private(set) var pendingPasswordChange: PendingPasswordChange?
    private(set) var isPasswordChangedNoticeVisible = false

    private let authService: AuthService
    private let storage: SessionStorage

    init(authService: AuthService, storage: SessionStorage) {
        self.authService = authService
        self.storage = storage
        self.session = storage.load()
    }

    var isAuthenticated: Bool { session != nil }

    func login(phone: String, password: String) async throws {
        let newSession = try await authService.login(phone: phone, password: password)
        if newSession.mustChangePassword {
            pendingPasswordChange = PendingPasswordChange(session: newSession, temporaryPassword: password)
            Log.auth.info("Вхід з тимчасовим паролем: потрібна зміна пароля")
        } else {
            try storage.save(newSession)
            session = newSession
            Log.auth.info("Вхід виконано")
        }
    }

    func completeFirstLogin(newPassword: String) async throws {
        guard let pending = pendingPasswordChange else { throw AppError.sessionExpired }
        let newSession = try await perform {
            try await authService.changePassword(
                current: pending.temporaryPassword, new: newPassword, accessToken: pending.session.accessToken
            )
        }
        try storage.save(newSession)
        pendingPasswordChange = nil
        session = newSession
        isPasswordChangedNoticeVisible = true
        Log.auth.info("Пароль встановлено")
    }

    func changePassword(current: String, new: String) async throws {
        guard let session else { throw AppError.sessionExpired }
        let newSession = try await perform {
            try await authService.changePassword(current: current, new: new, accessToken: session.accessToken)
        }
        try storage.save(newSession)
        self.session = newSession
        isPasswordChangedNoticeVisible = true
        Log.auth.info("Пароль змінено")
    }

    func dismissPasswordChangedNotice() {
        isPasswordChangedNoticeVisible = false
    }

    func logout() {
        let token = session?.accessToken ?? pendingPasswordChange?.session.accessToken
        clearSession()
        guard let token else { return }
        let service = authService
        Task { await service.logout(accessToken: token) }
    }

    func clearSession() {
        storage.clear()
        session = nil
        pendingPasswordChange = nil
        isPasswordChangedNoticeVisible = false
        Log.auth.info("Сесію очищено")
    }

    private func perform(_ operation: () async throws -> AuthSession) async throws -> AuthSession {
        do {
            return try await operation()
        } catch AppError.sessionExpired {
            clearSession()
            throw AppError.sessionExpired
        }
    }
}
