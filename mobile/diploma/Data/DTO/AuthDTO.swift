import Foundation

struct LoginRequestDTO: Codable, Sendable {
    let phone: String
    let password: String
}

struct ChangePasswordRequestDTO: Codable, Sendable {
    let currentPassword: String
    let newPassword: String
}

struct LoginResponseDTO: Codable, Sendable {
    let accessToken: String
    let mustChangePassword: Bool
    let courier: CourierDTO?
}

struct StatusUpdateRequestDTO: Codable, Sendable {
    let status: ParcelStatus
    let reason: FailureReason?
    let comment: String?
}
