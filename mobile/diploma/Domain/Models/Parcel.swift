import Foundation

struct Dimensions: Sendable, Hashable {
    let length: Int
    let width: Int
    let height: Int
}

struct Parcel: Identifiable, Sendable, Hashable {
    let id: String
    let address: String
    let city: String
    let coordinate: Coordinate
    let weightKg: Double
    let dimensionsCm: Dimensions
    let priority: Priority
    var status: ParcelStatus
    var failureReason: FailureReason?
    var failureComment: String?
}
