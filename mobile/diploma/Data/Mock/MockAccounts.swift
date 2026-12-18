import Foundation

actor MockAccounts {
    static let mariaPhoneDigits = "380672145510"
    static let firstLoginPhoneDigits = "380503880247"

    private struct Account {
        var password: String
        var isTemporary: Bool
        let courier: Courier
    }

    private var accounts: [String: Account] = [
        mariaPhoneDigits: Account(
            password: "courier123",
            isTemporary: false,
            courier: Courier(id: "courier-1", fullName: "Марія Коваленко", phone: "+380672145510", type: .car)
        ),
        firstLoginPhoneDigits: Account(
            password: "Tmp-4Kq7x",
            isTemporary: true,
            courier: Courier(id: "courier-2", fullName: "Андрій Шевчук", phone: "+380503880247", type: .car)
        ),
    ]
    private(set) var activeCourierID: String?

    static func token(forDigits digits: String) -> String { "mock-token-\(digits)" }

    private static func digits(fromToken token: String) -> String {
        token.replacingOccurrences(of: "mock-token-", with: "")
    }

    func login(digits: String, password: String) throws -> AuthSession {
        guard let account = accounts[digits], account.password == password else {
            throw AppError.invalidCredentials
        }
        activeCourierID = account.courier.id
        return AuthSession(
            accessToken: Self.token(forDigits: digits),
            courier: account.courier,
            mustChangePassword: account.isTemporary
        )
    }

    func changePassword(current: String, new: String, token: String) throws -> AuthSession {
        let digits = Self.digits(fromToken: token)
        guard var account = accounts[digits] else { throw AppError.sessionExpired }
        guard account.password == current else {
            throw AppError.rejected(String(localized: "Невірний поточний пароль"))
        }
        guard new != current else {
            throw AppError.rejected(String(localized: "Новий пароль має відрізнятися від поточного"))
        }
        guard PasswordRules.evaluate(password: new, confirmation: new).isSatisfied else {
            throw AppError.rejected(String(localized: "Пароль не відповідає правилам"))
        }
        account.password = new
        account.isTemporary = false
        accounts[digits] = account
        activeCourierID = account.courier.id
        return AuthSession(accessToken: token, courier: account.courier, mustChangePassword: false)
    }

    func logout() {
        activeCourierID = nil
    }
}
