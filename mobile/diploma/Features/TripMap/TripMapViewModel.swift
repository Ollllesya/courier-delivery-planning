import CoreLocation
import Foundation
import Observation

struct StopMarker: Identifiable {
    let id: String
    let order: Int
    let coordinate: CLLocationCoordinate2D
    let status: ParcelStatus
    let isNext: Bool
    let accessibilityLabel: String
}

struct TripOption: Identifiable {
    let id: String
    let title: String
    let isSelected: Bool
}

struct NextStopCardModel {
    let parcelID: Parcel.ID
    let order: Int
    let address: String
    let subtitle: String
    let isHighPriority: Bool
}

@MainActor
@Observable
final class TripMapViewModel {
    enum ScreenState {
        case loading
        case failed(String)
        case empty
        case content
    }

    enum CardState {
        case nextStop(NextStopCardModel)
        case tripCompleted
        case allCompleted
    }

    private var selectedTripID: String?
    var isNoNavigatorAlertShown = false

    private let routeStore: RouteStore
    private let router: Router
    private let locationService: LocationService
    private let navigationLauncher: NavigationLauncher
    private let settings: SettingsStore

    init(
        routeStore: RouteStore,
        router: Router,
        locationService: LocationService,
        navigationLauncher: NavigationLauncher,
        settings: SettingsStore
    ) {
        self.routeStore = routeStore
        self.router = router
        self.locationService = locationService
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

    private var displayedTrip: Trip? {
        guard let plan = routeStore.plan else { return nil }
        if let selectedTripID, let trip = plan.trips.first(where: { $0.id == selectedTripID }) {
            return trip
        }
        return plan.currentTrip ?? plan.trips.max { $0.number < $1.number }
    }

    private var orderedStops: [Stop] {
        displayedTrip?.stops.sorted { $0.order < $1.order } ?? []
    }

    var depotName: String { routeStore.plan?.depot.name ?? "" }
    var depotCoordinate: CLLocationCoordinate2D? { routeStore.plan?.depot.coordinate.clLocation }

    var markers: [StopMarker] {
        let nextID = nextStop?.id
        return orderedStops.map { stop in
            StopMarker(
                id: stop.id,
                order: stop.order,
                coordinate: stop.parcel.coordinate.clLocation,
                status: stop.parcel.status,
                isNext: stop.id == nextID,
                accessibilityLabel: String(localized: "Зупинка \(stop.order), \(stop.parcel.address)")
            )
        }
    }

    var routeCoordinates: [CLLocationCoordinate2D] {
        guard let depot = depotCoordinate, !orderedStops.isEmpty else { return [] }
        if let path = displayedTrip?.path, path.count >= 2 { return path.map(\.clLocation) }
        return [depot] + orderedStops.map { $0.parcel.coordinate.clLocation } + [depot]
    }

    var otherRoutes: [[CLLocationCoordinate2D]] {
        guard let plan = routeStore.plan, let depot = depotCoordinate else { return [] }
        let currentID = displayedTrip?.id
        return plan.trips.filter { $0.id != currentID && !$0.stops.isEmpty }.map { trip in
            if let path = trip.path, path.count >= 2 { return path.map(\.clLocation) }
            return [depot] + trip.stops.sorted { $0.order < $1.order }.map { $0.parcel.coordinate.clLocation } + [depot]
        }
    }

    var cameraCoordinates: [Coordinate] {
        guard let depot = routeStore.plan?.depot.coordinate else { return [] }
        return [depot] + orderedStops.map(\.parcel.coordinate)
    }

    var cameraKey: String? { displayedTrip?.id }

    var tripMenuTitle: String {
        displayedTrip.map(Self.title(for:)) ?? ""
    }

    var tripOptions: [TripOption] {
        let current = displayedTrip?.id
        return (routeStore.plan?.trips ?? [])
            .sorted { $0.number < $1.number }
            .map { TripOption(id: $0.id, title: Self.title(for: $0), isSelected: $0.id == current) }
    }

    private var nextStop: Stop? {
        orderedStops.first { $0.parcel.status == .assigned }
    }

    var cardState: CardState {
        if let stop = nextStop {
            let parcel = stop.parcel
            return .nextStop(NextStopCardModel(
                parcelID: parcel.id,
                order: stop.order,
                address: parcel.address,
                subtitle: String(localized: "№ \(parcel.id) · \(DisplayFormatters.weight(parcel.weightKg))"),
                isHighPriority: parcel.priority == .high
            ))
        }
        return routeStore.plan?.currentTrip == nil ? .allCompleted : .tripCompleted
    }

    func onAppear() async {
        await routeStore.load()
        locationService.requestWhenInUse()
    }

    func didSelectTrip(_ id: String) {
        selectedTripID = id
    }

    func didTapRetry() {
        Task { await routeStore.refresh() }
    }

    func didTapDetails() {
        if case .nextStop(let card) = cardState {
            router.push(.parcel(id: card.parcelID))
        }
    }

    func didTapNavigation() {
        guard let parcel = nextStop?.parcel, let courier = routeStore.plan?.courier else { return }
        let isOpened = navigationLauncher.openDirections(
            to: parcel.coordinate,
            address: parcel.address,
            mode: courier.type,
            app: settings.preferredNavigator
        )
        if !isOpened { isNoNavigatorAlertShown = true }
    }

    private static func title(for trip: Trip) -> String {
        let stops = String(localized: "\(trip.stops.count) зупинок")
        return String(localized: "Рейс \(trip.number) · \(stops)")
    }
}
