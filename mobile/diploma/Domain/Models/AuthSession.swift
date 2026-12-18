import Foundation

struct AuthSession: Codable, Sendable, Hashable {
    let accessToken: String
    let courier: Courier
    let mustChangePassword: Bool

    init(accessToken: String, courier: Courier, mustChangePassword: Bool = false) {
        self.accessToken = accessToken
        self.courier = courier
        self.mustChangePassword = mustChangePassword
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        accessToken = try container.decode(String.self, forKey: .accessToken)
        courier = try container.decode(Courier.self, forKey: .courier)
        mustChangePassword = try container.decodeIfPresent(Bool.self, forKey: .mustChangePassword) ?? false
    }
}
