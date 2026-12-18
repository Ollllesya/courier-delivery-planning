import Foundation

struct FlexibleID: Codable, Sendable, Hashable {
    let value: String

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let text = try? container.decode(String.self) {
            value = text
        } else if let number = try? container.decode(Int.self) {
            value = String(number)
        } else {
            throw DecodingError.typeMismatch(
                String.self,
                .init(codingPath: decoder.codingPath, debugDescription: "Очікувався рядок або число")
            )
        }
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(value)
    }
}

struct CoordinateDTO: Codable, Sendable {
    let lat: Double
    let lng: Double
}

struct CourierDTO: Codable, Sendable {
    let id: FlexibleID
    let fullName: String
    let phone: String
    let type: CourierType
}

struct DepotDTO: Codable, Sendable {
    let name: String
    let coordinate: CoordinateDTO
}

struct DimensionsDTO: Codable, Sendable {
    let length: Double
    let width: Double
    let height: Double
}

struct ParcelDTO: Codable, Sendable {
    let id: String
    let address: String
    let city: String
    let coordinate: CoordinateDTO
    let weightKg: Double
    let dimensionsCm: DimensionsDTO
    let priority: Priority
    let status: ParcelStatus
    let failureReason: FailureReason?
    let failureComment: String?
}

struct StopDTO: Codable, Sendable {
    let id: FlexibleID
    let order: Int
    let parcel: ParcelDTO
}

struct TripDTO: Codable, Sendable {
    let id: FlexibleID
    let number: Int
    let stops: [StopDTO]
    let path: [CoordinateDTO]?
}

struct DayPlanDTO: Codable, Sendable {
    let date: String
    let courier: CourierDTO
    let depot: DepotDTO
    let shiftStart: String
    let shiftEnd: String
    let trips: [TripDTO]
}
