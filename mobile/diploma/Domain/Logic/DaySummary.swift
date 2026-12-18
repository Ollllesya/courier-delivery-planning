import Foundation

struct DaySummary: Sendable, Hashable {
    let delivered: Int
    let failed: Int
    let remaining: Int

    var total: Int { delivered + failed + remaining }

    var completionFraction: Double {
        total == 0 ? 0 : Double(delivered + failed) / Double(total)
    }
}

extension DayPlan {
    var summary: DaySummary {
        let parcels = trips.flatMap(\.stops).map(\.parcel)
        return DaySummary(
            delivered: parcels.filter { $0.status == .delivered }.count,
            failed: parcels.filter { $0.status == .failed }.count,
            remaining: parcels.filter { $0.status == .assigned }.count
        )
    }

    func replacing(_ parcel: Parcel) -> DayPlan {
        var copy = self
        copy.trips = trips.map { trip in
            var trip = trip
            trip.stops = trip.stops.map { stop in
                var stop = stop
                if stop.parcel.id == parcel.id { stop.parcel = parcel }
                return stop
            }
            return trip
        }
        return copy
    }
}
