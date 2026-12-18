import Foundation

struct Stop: Identifiable, Sendable, Hashable {
    let id: String
    let order: Int
    var parcel: Parcel
}
