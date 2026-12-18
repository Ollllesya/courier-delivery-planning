import Foundation

struct LiveRouteService: RouteService {
    let baseURL: URL
    let sessionStorage: SessionStorage

    func fetchTodayPlan() async throws -> DayPlan {
        let dto: DayPlanDTO = try await client().send(.get, path: "me/route", token: try token())
        return try dto.toDomain()
    }

    func updateStatus(
        parcelID: Parcel.ID,
        status: ParcelStatus,
        reason: FailureReason?,
        comment: String?
    ) async throws -> Parcel {
        let body = StatusUpdateRequestDTO(status: status, reason: reason, comment: comment)
        let dto: ParcelDTO = try await client().send(
            .patch, path: "parcels/\(parcelID)/status", body: body, token: try token()
        )
        return dto.domain
    }

    private func client() -> APIClient {
        APIClient(baseURL: baseURL)
    }

    private func token() throws -> String {
        guard let session = sessionStorage.load() else { throw AppError.sessionExpired }
        return session.accessToken
    }
}
