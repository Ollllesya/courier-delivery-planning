import Foundation

extension DayPlan {
    private var orderedStops: [Stop] {
        trips.sorted { $0.number < $1.number }.flatMap { $0.stops.sorted { $0.order < $1.order } }
    }

    func location(ofParcel parcelID: Parcel.ID) -> (trip: Trip, stop: Stop)? {
        for trip in trips {
            if let stop = trip.stops.first(where: { $0.parcel.id == parcelID }) {
                return (trip, stop)
            }
        }
        return nil
    }

    func nextAssignedStop(after parcelID: Parcel.ID) -> Stop? {
        let stops = orderedStops
        guard let index = stops.firstIndex(where: { $0.parcel.id == parcelID }) else { return nil }
        return stops[(index + 1)...].first { $0.parcel.status == .assigned }
    }
}
