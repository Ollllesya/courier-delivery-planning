import Foundation

protocol RouteService: Sendable {
    func fetchTodayPlan() async throws -> DayPlan
    func updateStatus(
        parcelID: Parcel.ID,
        status: ParcelStatus,
        reason: FailureReason?,
        comment: String?
    ) async throws -> Parcel
}
