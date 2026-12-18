import Foundation

enum AppError: Error, LocalizedError, Equatable, Sendable {
    case noConnection
    case sessionExpired
    case invalidCredentials
    case temporaryPasswordExpired
    case passwordChangeRequired
    case serverUnavailable
    case invalidData
    case rejected(String)
    case unknown

    var errorDescription: String? {
        switch self {
        case .noConnection:
            String(localized: "Немає підключення до інтернету")
        case .sessionExpired:
            String(localized: "Сесія завершилась. Увійдіть знову")
        case .invalidCredentials:
            String(localized: "Невірний номер телефону або пароль")
        case .temporaryPasswordExpired:
            String(localized: "Тимчасовий пароль застарів. Зверніться до диспетчера")
        case .passwordChangeRequired:
            String(localized: "Спочатку встановіть власний пароль")
        case .serverUnavailable:
            String(localized: "Сервер недоступний. Спробуйте пізніше")
        case .invalidData:
            String(localized: "Отримано некоректні дані")
        case .rejected(let message):
            message
        case .unknown:
            String(localized: "Сталася невідома помилка")
        }
    }
}

extension AppError {
    static func from(_ error: Error) -> AppError {
        if let appError = error as? AppError { return appError }
        if let urlError = error as? URLError {
            switch urlError.code {
            case .notConnectedToInternet, .networkConnectionLost, .timedOut, .cannotConnectToHost,
                 .cannotFindHost:
                return .noConnection
            default: return .serverUnavailable
            }
        }
        if error is DecodingError { return .invalidData }
        return .unknown
    }
}
