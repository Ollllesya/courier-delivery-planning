import Foundation

struct StopRowModel: Identifiable, Hashable {
    let id: String
    let parcelID: String
    let order: Int
    let address: String
    let subtitle: String
    let status: ParcelStatus
    let isHighPriority: Bool
    let isNext: Bool
    let statusText: String?
    let accessibilityLabel: String

    var isCompleted: Bool { status != .assigned }
}

struct TripSectionModel: Identifiable, Hashable {
    let id: String
    let title: String
    let statusText: String
    let status: TripStatus
    let rows: [StopRowModel]
}
