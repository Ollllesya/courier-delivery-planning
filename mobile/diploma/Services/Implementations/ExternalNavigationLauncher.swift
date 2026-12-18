import MapKit
import OSLog
import UIKit

struct ExternalNavigationLauncher: NavigationLauncher {
    private static let googleScheme = "comgooglemaps"
    private static let appleScheme = "maps"

    @MainActor var isGoogleMapsInstalled: Bool {
        guard let url = URL(string: "\(Self.googleScheme)://") else { return false }
        return UIApplication.shared.canOpenURL(url)
    }

    @MainActor private var isAppleMapsAvailable: Bool {
        guard let url = URL(string: "\(Self.appleScheme)://") else { return false }
        return UIApplication.shared.canOpenURL(url)
    }

    @MainActor
    func openDirections(to coordinate: Coordinate, address: String, mode: CourierType, app: NavigatorApp) -> Bool {
        if app == .googleMaps, isGoogleMapsInstalled, openGoogleMaps(to: coordinate, mode: mode) {
            return true
        }
        if isAppleMapsAvailable, openAppleMaps(to: coordinate, address: address, mode: mode) {
            return true
        }
        if app != .googleMaps, isGoogleMapsInstalled {
            return openGoogleMaps(to: coordinate, mode: mode)
        }
        return false
    }

    @MainActor
    private func openGoogleMaps(to coordinate: Coordinate, mode: CourierType) -> Bool {
        let directionsMode = switch mode {
        case .walk: "walking"
        case .bike: "bicycling"
        case .car: "driving"
        }
        let link = "\(Self.googleScheme)://?daddr=\(coordinate.latitude),\(coordinate.longitude)&directionsmode=\(directionsMode)"
        guard let url = URL(string: link) else { return false }
        UIApplication.shared.open(url)
        return true
    }

    @MainActor
    private func openAppleMaps(to coordinate: Coordinate, address: String, mode: CourierType) -> Bool {
        let item = MKMapItem(placemark: MKPlacemark(coordinate: coordinate.clLocation))
        item.name = address
        let directionsMode = switch mode {
        case .walk: MKLaunchOptionsDirectionsModeWalking
        case .bike: MKLaunchOptionsDirectionsModeCycling
        case .car: MKLaunchOptionsDirectionsModeDriving
        }
        return item.openInMaps(launchOptions: [MKLaunchOptionsDirectionsModeKey: directionsMode])
    }
}
