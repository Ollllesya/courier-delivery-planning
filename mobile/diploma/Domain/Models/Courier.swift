import Foundation

struct Courier: Identifiable, Codable, Sendable, Hashable {
    let id: String
    let fullName: String
    let phone: String
    let type: CourierType
}
