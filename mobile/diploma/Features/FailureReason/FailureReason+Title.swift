import Foundation

extension FailureReason {
    var title: String {
        switch self {
        case .recipientAbsent: String(localized: "Отримувача немає на місці")
        case .refused: String(localized: "Отримувач відмовився")
        case .addressNotFound: String(localized: "Адресу не знайдено")
        case .other: String(localized: "Інша причина")
        }
    }
}
