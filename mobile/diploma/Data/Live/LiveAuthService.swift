import Foundation
import OSLog

struct LiveAuthService: AuthService {
    let baseURL: URL

    func login(phone: String, password: String) async throws -> AuthSession {
        let body = LoginRequestDTO(phone: "+" + PhoneFormatter.digits(from: phone), password: password)
        let response: LoginResponseDTO = try await client.send(
            .post, path: "auth/login", body: body, unauthorizedError: .invalidCredentials
        )
        return try response.toSession()
    }

    func changePassword(current: String, new: String, accessToken: String) async throws -> AuthSession {
        let body = ChangePasswordRequestDTO(currentPassword: current, newPassword: new)
        let response: LoginResponseDTO = try await client.send(
            .post, path: "auth/change-password", body: body, token: accessToken
        )
        return try response.toSession()
    }

    func logout(accessToken: String) async {
        do {
            try await client.sendIgnoringResponse(.post, path: "auth/logout", token: accessToken)
        } catch {
            Log.auth.error("Вихід на сервері не вдався: \(error.localizedDescription)")
        }
    }

    private var client: APIClient { APIClient(baseURL: baseURL) }
}
