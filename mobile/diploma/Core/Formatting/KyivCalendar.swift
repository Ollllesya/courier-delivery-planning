import Foundation

enum KyivCalendar {
    static let timeZone = TimeZone(identifier: "Europe/Kyiv") ?? .current

    static var calendar: Calendar {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = timeZone
        return calendar
    }

    static func startOfDay(_ text: String) -> Date? {
        date(day: text, time: "00:00")
    }

    static func date(day: String, time: String) -> Date? {
        let dayParts = day.split(separator: "-").compactMap { Int($0) }
        let timeParts = time.split(separator: ":").compactMap { Int($0) }
        guard dayParts.count == 3, timeParts.count >= 2 else { return nil }
        let components = DateComponents(
            timeZone: timeZone,
            year: dayParts[0], month: dayParts[1], day: dayParts[2],
            hour: timeParts[0], minute: timeParts[1]
        )
        return calendar.date(from: components)
    }
}
