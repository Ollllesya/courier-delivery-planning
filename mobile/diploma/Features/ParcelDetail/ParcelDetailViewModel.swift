import Foundation
import Observation

@MainActor
@Observable
final class ParcelDetailViewModel {
    struct Banner {
        let kind: StatusBanner.Kind
        let title: String
        let message: String?
    }

    private enum PendingAction { case deliver, revert }

    let parcelID: Parcel.ID

    var failureSheet: FailureReasonViewModel?

    private(set) var isUpdating = false
    var isNoNavigatorAlertShown = false
    private(set) var errorMessage: String?
    private(set) var successFeedbackCount = 0
    private var pendingAction: PendingAction?

    private let routeStore: RouteStore
    private let router: Router
    private let navigationLauncher: NavigationLauncher
    private let settings: SettingsStore

    init(
        parcelID: Parcel.ID,
        routeStore: RouteStore,
        router: Router,
        navigationLauncher: NavigationLauncher,
        settings: SettingsStore
    ) {
        self.parcelID = parcelID
        self.routeStore = routeStore
        self.router = router
        self.navigationLauncher = navigationLauncher
        self.settings = settings
    }

    private var location: (trip: Trip, stop: Stop)? {
        routeStore.plan?.location(ofParcel: parcelID)
    }

    var parcel: Parcel? { location?.stop.parcel }

    var title: String { String(localized: "Посилка \(parcelID)") }

    var subtitle: String {
        guard let location else { return "" }
        return String(localized: "Рейс \(location.trip.number) · зупинка \(location.stop.order)")
    }

    var weightText: String { parcel.map { DisplayFormatters.weight($0.weightKg) } ?? "" }
    var dimensionsText: String { parcel.map { DisplayFormatters.dimensions($0.dimensionsCm) } ?? "" }

    var status: ParcelStatus { parcel?.status ?? .assigned }

    var statusText: String {
        switch status {
        case .assigned: String(localized: "Призначена")
        case .delivered: String(localized: "Доставлено")
        case .failed: String(localized: "Не вдалося доставити")
        }
    }

    var isAssigned: Bool { status == .assigned }

    var banner: Banner? {
        guard let parcel else { return nil }
        switch parcel.status {
        case .assigned:
            return nil
        case .delivered:
            return Banner(
                kind: .success,
                title: String(localized: "Посилку доставлено"),
                message: String(localized: "Диспетчер бачить новий статус")
            )
        case .failed:
            var lines: [String] = []
            if let reason = parcel.failureReason {
                lines.append(String(localized: "Причина: \(reason.title.lowercased())"))
            }
            if let comment = parcel.failureComment, !comment.isEmpty {
                lines.append(String(localized: "Коментар: \(comment)"))
            }
            return Banner(
                kind: .danger,
                title: String(localized: "Позначено: не вдалося доставити"),
                message: lines.isEmpty ? nil : lines.joined(separator: "\n")
            )
        }
    }

    func didTapOpenNavigation() {
        guard let parcel, let courier = routeStore.plan?.courier else { return }
        let isOpened = navigationLauncher.openDirections(
            to: parcel.coordinate,
            address: parcel.address,
            mode: courier.type,
            app: settings.preferredNavigator
        )
        if !isOpened { isNoNavigatorAlertShown = true }
    }

    func didTapDelivered() {
        perform(.deliver)
    }

    func didTapFailed() {
        guard !isUpdating else { return }
        failureSheet = FailureReasonViewModel(parcelID: parcelID, routeStore: routeStore) { [weak self] in
            self?.failureSheet = nil
        }
    }

    func didTapChangeStatus() {
        perform(.revert)
    }

    func didTapRetry() {
        if let pendingAction { perform(pendingAction) }
    }

    func didTapNextStop() {
        if let next = routeStore.plan?.nextAssignedStop(after: parcelID) {
            router.replaceTop(with: .parcel(id: next.parcel.id))
        } else {
            router.popToRoot()
        }
    }

    private func perform(_ action: PendingAction) {
        guard !isUpdating else { return }
        isUpdating = true
        errorMessage = nil
        pendingAction = action
        Task { await run(action) }
    }

    private func run(_ action: PendingAction) async {
        defer { isUpdating = false }
        do {
            switch action {
            case .deliver:
                try await routeStore.updateStatus(parcelID: parcelID, to: .delivered)
                successFeedbackCount += 1
            case .revert:
                try await routeStore.updateStatus(parcelID: parcelID, to: .assigned)
            }
            pendingAction = nil
        } catch is CancellationError {
            pendingAction = nil
        } catch {
            errorMessage = AppError.from(error).localizedDescription
        }
    }
}
