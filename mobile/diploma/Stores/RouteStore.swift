import Foundation
import OSLog
import Observation

@MainActor
@Observable
final class RouteStore {
    private(set) var state: LoadState<DayPlan> = .idle
    private(set) var refreshError: AppError?

    var onSessionExpired: (() -> Void)?

    private let service: RouteService
    private var fetchTask: Task<Void, Never>?

    init(service: RouteService) {
        self.service = service
    }

    var plan: DayPlan? {
        if case .loaded(let plan) = state { plan } else { nil }
    }

    func load() async {
        guard plan == nil else { return }
        await runFetch()
    }

    func refresh() async {
        await runFetch()
    }

    @discardableResult
    func updateStatus(
        parcelID: Parcel.ID,
        to status: ParcelStatus,
        reason: FailureReason? = nil,
        comment: String? = nil
    ) async throws -> Parcel {
        do {
            let parcel = try await service.updateStatus(
                parcelID: parcelID, status: status, reason: reason, comment: comment
            )
            if let plan { state = .loaded(plan.replacing(parcel)) }
            Task { await refresh() }
            return parcel
        } catch is CancellationError {
            throw CancellationError()
        } catch {
            throw handle(error)
        }
    }

    func clear() {
        state = .idle
        refreshError = nil
    }

    private func runFetch() async {
        if let fetchTask {
            await fetchTask.value
            return
        }
        if plan == nil { state = .loading }
        let task = Task {
            await fetch()
            fetchTask = nil
        }
        fetchTask = task
        await task.value
    }

    private func fetch() async {
        do {
            state = .loaded(try await service.fetchTodayPlan())
            refreshError = nil
        } catch is CancellationError {
            if plan == nil { state = .idle }
        } catch {
            let appError = handle(error)
            if plan == nil { state = .failed(appError) } else { refreshError = appError }
        }
    }

    private func handle(_ error: Error) -> AppError {
        let appError = AppError.from(error)
        Log.route.error("Помилка: \(appError.localizedDescription)")
        if appError == .sessionExpired { onSessionExpired?() }
        return appError
    }
}
