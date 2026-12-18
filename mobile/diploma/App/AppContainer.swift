import Foundation
import Observation
import OSLog

@MainActor
@Observable
final class AppContainer {
    let environment: AppEnvironment
    let sessionStore: SessionStore
    let routeStore: RouteStore
    let settingsStore: SettingsStore
    let navigationLauncher: NavigationLauncher
    let locationService: LocationService

    init(environment: AppEnvironment = .current) {
        self.environment = environment

        let sessionStorage = KeychainSessionStorage()
        let authService: AuthService
        let routeService: RouteService
        switch environment {
        case .mock:
            let config = MockConfig()
            let accounts = MockAccounts()
            authService = MockAuthService(config: config, accounts: accounts)
            routeService = MockRouteService(config: config, accounts: accounts)
        case .live(let baseURL):
            authService = LiveAuthService(baseURL: baseURL)
            routeService = LiveRouteService(baseURL: baseURL, sessionStorage: sessionStorage)
        }

        let sessionStore = SessionStore(authService: authService, storage: sessionStorage)
        let routeStore = RouteStore(service: routeService)
        routeStore.onSessionExpired = { [weak sessionStore, weak routeStore] in
            sessionStore?.clearSession()
            routeStore?.clear()
        }
        self.sessionStore = sessionStore
        self.routeStore = routeStore
        self.settingsStore = UserDefaultsSettingsStore()
        self.navigationLauncher = ExternalNavigationLauncher()
        self.locationService = CoreLocationService()
        Log.app.info("Контейнер створено")
    }
}
