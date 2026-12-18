import Foundation

enum AppEnvironment: Sendable, Equatable {
    case mock
    case live(baseURL: URL)

    static let defaultBaseURL = URL(string: "http://127.0.0.1:8000/api/v1") ?? URL(fileURLWithPath: "/")

    static let current: AppEnvironment = resolve(ProcessInfo.processInfo.environment)

    static func resolve(_ variables: [String: String]) -> AppEnvironment {
        if variables["API_MODE"]?.lowercased() == "mock" { return .mock }
        let custom = variables["API_BASE_URL"].flatMap { URL(string: $0) }
        return .live(baseURL: custom ?? defaultBaseURL)
    }
}
