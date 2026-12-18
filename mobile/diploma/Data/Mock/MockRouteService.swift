import Foundation

actor MockRouteService: RouteService {
    private let config: MockConfig
    private let accounts: MockAccounts
    private var plan: DayPlan?

    init(config: MockConfig, accounts: MockAccounts = MockAccounts()) {
        self.config = config
        self.accounts = accounts
    }

    func fetchTodayPlan() async throws -> DayPlan {
        try await config.simulateNetwork()
        if let plan {
            return await isPlanOwnerActive(plan) ? plan : Self.emptyPlan(for: await accounts.activeCourierID, like: plan)
        }
        let loaded = Self.rebasedToToday(try MockDataLoader.loadDayPlanDTO().toDomain())
        plan = loaded
        return await isPlanOwnerActive(loaded) ? loaded : Self.emptyPlan(for: await accounts.activeCourierID, like: loaded)
    }

    private func isPlanOwnerActive(_ plan: DayPlan) async -> Bool {
        let active = await accounts.activeCourierID
        return active == nil || active == plan.courier.id
    }

    private static func emptyPlan(for courierID: String?, like plan: DayPlan) -> DayPlan {
        DayPlan(
            date: plan.date,
            courier: plan.courier,
            depot: plan.depot,
            shiftStart: plan.shiftStart,
            shiftEnd: plan.shiftEnd,
            trips: []
        )
    }

    func updateStatus(
        parcelID: Parcel.ID,
        status: ParcelStatus,
        reason: FailureReason?,
        comment: String?
    ) async throws -> Parcel {
        try await config.simulateNetwork()
        guard let current = plan,
              var parcel = current.trips.flatMap(\.stops).map(\.parcel).first(where: { $0.id == parcelID })
        else { throw AppError.invalidData }

        parcel.status = status
        parcel.failureReason = status == .failed ? reason : nil
        parcel.failureComment = status == .failed ? comment : nil
        plan = current.replacing(parcel)
        return parcel
    }

    private static func rebasedToToday(_ plan: DayPlan) -> DayPlan {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(identifier: "Europe/Kyiv") ?? .current
        let today = calendar.startOfDay(for: .now)

        func moved(_ date: Date) -> Date {
            let time = calendar.dateComponents([.hour, .minute], from: date)
            return calendar.date(byAdding: time, to: today) ?? date
        }
        return DayPlan(
            date: today,
            courier: plan.courier,
            depot: plan.depot,
            shiftStart: moved(plan.shiftStart),
            shiftEnd: moved(plan.shiftEnd),
            trips: plan.trips
        )
    }
}
