import Foundation

struct DayPlan: Sendable {
    let date: Date
    let courier: Courier
    let depot: Depot
    let shiftStart: Date
    let shiftEnd: Date
    var trips: [Trip]
}
