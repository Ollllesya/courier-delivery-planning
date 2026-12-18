import Foundation

enum TripStatus: Sendable, Hashable {
    case completed, current, upcoming
}

extension Trip {
    var isCompleted: Bool {
        stops.allSatisfy { $0.parcel.status != .assigned }
    }
}

extension DayPlan {
    var currentTrip: Trip? {
        trips.sorted { $0.number < $1.number }.first { !$0.isCompleted }
    }

    func status(of trip: Trip) -> TripStatus {
        if trip.isCompleted { return .completed }
        return trip.id == currentTrip?.id ? .current : .upcoming
    }

    var nextStop: Stop? {
        currentTrip?.stops
            .sorted { $0.order < $1.order }
            .first { $0.parcel.status == .assigned }
    }
}
