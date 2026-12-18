import Foundation

protocol AuthService: Sendable {
    func login(phone: String, password: String) async throws -> AuthSession
    func changePassword(current: String, new: String, accessToken: String) async throws -> AuthSession
    func logout(accessToken: String) async
}
