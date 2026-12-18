import Foundation

struct Trip: Identifiable, Sendable, Hashable {
    let id: String
    let number: Int
    var stops: [Stop]
    var path: [Coordinate]? = nil
}
