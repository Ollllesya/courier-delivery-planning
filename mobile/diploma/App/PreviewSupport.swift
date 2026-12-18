import Foundation

@MainActor
enum PreviewSupport {
    private static let config = MockConfig(latencyMilliseconds: 0...0)

    static let sessionStore = SessionStore(
        authService: MockAuthService(config: config),
        storage: PreviewSessionStorage()
    )

    static let routeStore = RouteStore(service: MockRouteService(config: config))

    static var loadedRouteStore: RouteStore {
        let store = RouteStore(service: MockRouteService(config: config))
        Task { await store.load() }
        return store
    }

    static let locationService: LocationService = PreviewLocationService()
    static let navigationLauncher: NavigationLauncher = PreviewNavigationLauncher()
    static let settings: SettingsStore = UserDefaultsSettingsStore(defaults: UserDefaults(suiteName: "preview") ?? .standard)
}

private struct PreviewSessionStorage: SessionStorage {
    func load() -> AuthSession? { nil }
    func save(_ session: AuthSession) throws {}
    func clear() {}
}

private struct PreviewNavigationLauncher: NavigationLauncher {
    var isGoogleMapsInstalled: Bool { false }
    func openDirections(to coordinate: Coordinate, address: String, mode: CourierType, app: NavigatorApp) -> Bool { true }
}

@MainActor
private final class PreviewLocationService: LocationService {
    var authorizationStatus: LocationAuthorization { .denied }
    func requestWhenInUse() {}
}
