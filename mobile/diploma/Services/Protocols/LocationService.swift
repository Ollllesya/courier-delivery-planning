import Foundation

enum LocationAuthorization: Sendable {
    case notDetermined, denied, authorized
}

@MainActor
protocol LocationService: AnyObject {
    var authorizationStatus: LocationAuthorization { get }
    func requestWhenInUse()
}
