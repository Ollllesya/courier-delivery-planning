import Foundation

struct MockAuthService: AuthService {
    let config: MockConfig
    let accounts: MockAccounts

    init(config: MockConfig, accounts: MockAccounts = MockAccounts()) {
        self.config = config
        self.accounts = accounts
    }

    func login(phone: String, password: String) async throws -> AuthSession {
        try await config.simulateNetwork()
        return try await accounts.login(digits: PhoneFormatter.digits(from: phone), password: password)
    }

    func changePassword(current: String, new: String, accessToken: String) async throws -> AuthSession {
        try await config.simulateNetwork()
        return try await accounts.changePassword(current: current, new: new, token: accessToken)
    }

    func logout(accessToken: String) async {
        await accounts.logout()
    }
}
