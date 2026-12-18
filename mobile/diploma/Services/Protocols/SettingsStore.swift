import Foundation

protocol SettingsStore: AnyObject {
    var preferredNavigator: NavigatorApp { get set }
}
