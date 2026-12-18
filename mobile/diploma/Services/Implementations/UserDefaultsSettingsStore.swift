import Foundation

final class UserDefaultsSettingsStore: SettingsStore {
    private let defaults: UserDefaults
    private let navigatorKey = "preferredNavigator"

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    var preferredNavigator: NavigatorApp {
        get { defaults.string(forKey: navigatorKey).flatMap(NavigatorApp.init(rawValue:)) ?? .appleMaps }
        set { defaults.set(newValue.rawValue, forKey: navigatorKey) }
    }
}
