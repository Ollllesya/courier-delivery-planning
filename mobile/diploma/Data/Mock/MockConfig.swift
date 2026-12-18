import Foundation

struct MockConfig: Sendable {
    var failureRate: Double = 0
    var latencyMilliseconds: ClosedRange<Int> = 300...800

    func simulateNetwork() async throws {
        try await Task.sleep(for: .milliseconds(Int.random(in: latencyMilliseconds)))
        if Double.random(in: 0..<1) < failureRate {
            throw AppError.serverUnavailable
        }
    }
}
