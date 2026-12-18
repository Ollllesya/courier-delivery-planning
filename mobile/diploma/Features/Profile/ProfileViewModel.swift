import Foundation
import Observation

struct NavigatorOption: Identifiable {
    let app: NavigatorApp
    let title: String
    let isEnabled: Bool
    let isSelected: Bool
    var id: NavigatorApp { app }
}

@MainActor
@Observable
final class ProfileViewModel {
    var isLogoutConfirmationPresented = false
    var isChangePasswordPresented = false

    private(set) var selectedNavigator: NavigatorApp

    private let routeStore: RouteStore
    private let sessionStore: SessionStore
    private let settings: SettingsStore
    private let navigationLauncher: NavigationLauncher

    init(
        routeStore: RouteStore,
        sessionStore: SessionStore,
        settings: SettingsStore,
        navigationLauncher: NavigationLauncher
    ) {
        self.routeStore = routeStore
        self.sessionStore = sessionStore
        self.settings = settings
        self.navigationLauncher = navigationLauncher
        self.selectedNavigator = settings.preferredNavigator
    }

    private var courier: Courier? {
        routeStore.plan?.courier ?? sessionStore.session?.courier
    }

    var fullName: String { courier?.fullName ?? "" }
    var initials: String { courier.map { DisplayFormatters.initials(of: $0.fullName) } ?? "" }

    var courierType: CourierType? { courier?.type }
    var typeTitle: String { courier.map { Self.typeText($0.type) } ?? "" }
    var phoneText: String { courier.map { PhoneFormatter.format($0.phone) } ?? "" }

    var subtitle: String {
        guard let courier else { return "" }
        return "\(Self.typeText(courier.type)) · \(PhoneFormatter.format(courier.phone))"
    }

    private var summary: DaySummary? { routeStore.plan?.summary }

    var sectionTitle: String {
        guard let plan = routeStore.plan else { return String(localized: "Сьогодні") }
        return String(localized: "Сьогодні, \(DisplayFormatters.dayMonth(plan.date))")
    }

    var deliveredText: String { "\(summary?.delivered ?? 0)" }
    var failedText: String { "\(summary?.failed ?? 0)" }
    var remainingText: String { "\(summary?.remaining ?? 0)" }

    var tripsCountText: String { "\(routeStore.plan?.trips.count ?? 0)" }

    var currentTripText: String {
        guard let plan = routeStore.plan else { return "—" }
        guard let current = plan.currentTrip else { return String(localized: "завершено") }
        let position = plan.trips.sorted { $0.number < $1.number }.firstIndex { $0.id == current.id } ?? 0
        return String(localized: "\(position + 1) з \(plan.trips.count)")
    }

    var shiftText: String {
        routeStore.plan.map { DisplayFormatters.timeRange(from: $0.shiftStart, to: $0.shiftEnd) } ?? "—"
    }

    var selectedNavigatorTitle: String { Self.title(for: selectedNavigator, isInstalled: true) }

    var navigatorOptions: [NavigatorOption] {
        NavigatorApp.allCases.map { app in
            let isInstalled = app != .googleMaps || navigationLauncher.isGoogleMapsInstalled
            return NavigatorOption(
                app: app,
                title: Self.title(for: app, isInstalled: isInstalled),
                isEnabled: isInstalled,
                isSelected: app == selectedNavigator
            )
        }
    }

    func onAppear() async {
        await routeStore.load()
    }

    func didSelectNavigator(_ app: NavigatorApp) {
        selectedNavigator = app
        settings.preferredNavigator = app
    }

    func didTapChangePassword() {
        isChangePasswordPresented = true
    }

    func didTapLogout() {
        isLogoutConfirmationPresented = true
    }

    func didConfirmLogout() {
        routeStore.clear()
        sessionStore.logout()
    }

    private static func typeText(_ type: CourierType) -> String {
        switch type {
        case .car: String(localized: "Автокур'єр")
        case .bike: String(localized: "Велокур'єр")
        case .walk: String(localized: "Піший кур'єр")
        }
    }

    private static func title(for app: NavigatorApp, isInstalled: Bool) -> String {
        switch app {
        case .appleMaps: String(localized: "Apple Maps")
        case .googleMaps:
            isInstalled ? String(localized: "Google Maps") : String(localized: "Google Maps (не встановлено)")
        }
    }
}
