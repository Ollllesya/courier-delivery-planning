import Foundation

enum CourierType: String, Codable, Sendable {
    case walk, bike, car
}

enum Priority: String, Codable, Sendable {
    case medium, high
}

enum ParcelStatus: String, Codable, Sendable {
    case assigned, delivered, failed
}

enum FailureReason: String, Codable, Sendable, CaseIterable {
    case recipientAbsent
    case refused
    case addressNotFound
    case other
}
