import OSLog

enum Log {
    private static let subsystem = Bundle.main.bundleIdentifier ?? "MarshrutCourier"

    static let app = Logger(subsystem: subsystem, category: "app")
    static let network = Logger(subsystem: subsystem, category: "network")
    static let auth = Logger(subsystem: subsystem, category: "auth")
    static let route = Logger(subsystem: subsystem, category: "route")
}
