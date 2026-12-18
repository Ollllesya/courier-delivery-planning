import Foundation

protocol SessionStorage: Sendable {
    func load() -> AuthSession?
    func save(_ session: AuthSession) throws
    func clear()
}
