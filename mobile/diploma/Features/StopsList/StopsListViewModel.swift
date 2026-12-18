import Foundation
import Observation

@MainActor
@Observable
final class StopsListViewModel {
    enum ScreenState {
        case loading
        case failed(String)
        case empty
        case content
    }

    var failureSheet: FailureReasonViewModel?
    private(set) var isUpdating = false
    var isNoNavigatorAlertShown = false
    private(set) var errorMessage: String?
    private(set) var successFeedbackCount = 0

    private let routeStore: RouteStore
    private let router: Router
    private let navigationLauncher: NavigationLauncher
    private let settings: SettingsStore

    init(routeStore: RouteStore, router: Router, navigationLauncher: NavigationLauncher, settings: SettingsStore) {
        self.routeStore = routeStore
        self.router = router
        self.navigationLauncher = navigationLauncher
        self.settings = settings
    }

    var screenState: ScreenState {
        switch routeStore.state {
        case .idle, .loading: .loading
        case .failed(let error): .failed(error.localizedDescription)
        case .loaded(let plan): plan.trips.isEmpty ? .empty : .content
        }
    }

    var hasContent: Bool {
        if case .content = screenState { true } else { false }
    }

    var dayTitle: String {
        routeStore.plan.map { DisplayFormatters.dayTitle($0.date) } ?? ""
    }

    var initials: String {
        routeStore.plan.map { DisplayFormatters.initials(of: $0.courier.fullName) } ?? ""
    }

    var greeting: String {
        let name = routeStore.plan.map { DisplayFormatters.firstName(of: $0.courier.fullName) } ?? ""
        return String(localized: "Привіт, \(name)!")
    }

    var deliveredCount: Int { routeStore.plan?.summary.delivered ?? 0 }
    var totalCount: Int { routeStore.plan?.summary.total ?? 0 }

    var progressCaption: String {
        guard let plan = routeStore.plan else { return "" }
        let number = plan.currentTrip?.number ?? plan.trips.map(\.number).max() ?? 1
        return String(localized: "доставлено · рейс \(number) з \(plan.trips.count)")
    }

    var nextStopCard: NextStopCardModel? {
        guard let stop = routeStore.plan?.nextStop else { return nil }
        let parcel = stop.parcel
        let weight = DisplayFormatters.weight(parcel.weightKg)
        let dimensions = DisplayFormatters.dimensions(parcel.dimensionsCm)
        return NextStopCardModel(
            parcelID: parcel.id,
            order: stop.order,
            address: parcel.address,
            subtitle: String(localized: "№ \(parcel.id) · \(weight) · \(dimensions)"),
            isHighPriority: parcel.priority == .high
        )
    }

    var progressFraction: Double {
        routeStore.plan?.summary.completionFraction ?? 0
    }

    var sections: [TripSectionModel] {
        guard let plan = routeStore.plan else { return [] }
        let nextStopID = plan.nextStop?.id
        return plan.trips.sorted { $0.number < $1.number }.compactMap { trip in
            let status = plan.status(of: trip)
            let rows = trip.stops.sorted { $0.order < $1.order }
                .filter { $0.id != nextStopID }
                .map { row(for: $0, tripNumber: trip.number, nextStopID: nextStopID) }
            if rows.isEmpty { return nil }
            return TripSectionModel(
                id: trip.id,
                title: String(localized: "Рейс \(trip.number)"),
                statusText: Self.statusText(for: status),
                status: status,
                rows: rows
            )
        }
    }

    func onAppear() async {
        await routeStore.load()
    }

    func refresh() async {
        await routeStore.refresh()
    }

    func didTapRetry() {
        Task { await routeStore.refresh() }
    }

    func didSelect(_ row: StopRowModel) {
        router.push(.parcel(id: row.parcelID))
    }

    func didTapNextStopDetails() {
        if let card = nextStopCard { router.push(.parcel(id: card.parcelID)) }
    }

    func didTapDelivered() {
        guard let card = nextStopCard, !isUpdating else { return }
        isUpdating = true
        errorMessage = nil
        Task {
            defer { isUpdating = false }
            do {
                try await routeStore.updateStatus(parcelID: card.parcelID, to: .delivered)
                successFeedbackCount += 1
            } catch is CancellationError {
            } catch {
                errorMessage = AppError.from(error).localizedDescription
            }
        }
    }

    func didTapFailed() {
        guard let card = nextStopCard, !isUpdating else { return }
        failureSheet = FailureReasonViewModel(parcelID: card.parcelID, routeStore: routeStore) { [weak self] in
            self?.failureSheet = nil
        }
    }

    func didTapNavigation() {
        guard let parcel = routeStore.plan?.nextStop?.parcel, let courier = routeStore.plan?.courier else { return }
        let isOpened = navigationLauncher.openDirections(
            to: parcel.coordinate,
            address: parcel.address,
            mode: courier.type,
            app: settings.preferredNavigator
        )
        if !isOpened { isNoNavigatorAlertShown = true }
    }

    private func row(for stop: Stop, tripNumber: Int, nextStopID: String?) -> StopRowModel {
        let parcel = stop.parcel
        let weight = DisplayFormatters.weight(parcel.weightKg)
        let statusText: String? = switch parcel.status {
        case .assigned: nil
        case .delivered: String(localized: "Доставлено")
        case .failed: String(localized: "Не вдалося")
        }
        var spoken = [String(localized: "Зупинка \(stop.order), \(parcel.address)")]
        if parcel.priority == .high { spoken.append(String(localized: "високий пріоритет")) }
        if let statusText { spoken.append(statusText.lowercased()) }

        return StopRowModel(
            id: stop.id,
            parcelID: parcel.id,
            order: stop.order,
            address: parcel.address,
            subtitle: String(localized: "№ \(parcel.id) · \(weight)"),
            status: parcel.status,
            isHighPriority: parcel.priority == .high,
            isNext: stop.id == nextStopID,
            statusText: statusText,
            accessibilityLabel: spoken.joined(separator: ", ")
        )
    }

    private static func statusText(for status: TripStatus) -> String {
        switch status {
        case .completed: String(localized: "завершено")
        case .current: String(localized: "поточний")
        case .upcoming: String(localized: "після повернення в центр")
        }
    }
}
