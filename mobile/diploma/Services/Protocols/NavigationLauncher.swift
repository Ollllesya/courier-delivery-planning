import Foundation

protocol NavigationLauncher {
    @MainActor var isGoogleMapsInstalled: Bool { get }
    @MainActor func openDirections(to coordinate: Coordinate, address: String, mode: CourierType, app: NavigatorApp) -> Bool
}
