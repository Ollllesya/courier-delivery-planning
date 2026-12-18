import SwiftUI

struct LoadingView: View {
    var body: some View {
        ProgressView("Завантаження…")
            .font(AppFont.subheadline)
            .tint(AppColor.tint)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

struct EmptyStateView: View {
    let systemImage: String
    let title: LocalizedStringKey
    var message: LocalizedStringKey?

    var body: some View {
        ContentUnavailableView {
            Label(title, systemImage: systemImage)
        } description: {
            if let message { Text(message) }
        }
    }
}

struct ErrorStateView: View {
    let message: String
    let retry: () -> Void

    var body: some View {
        ContentUnavailableView {
            Label("Щось пішло не так", systemImage: "exclamationmark.triangle")
        } description: {
            Text(message)
        } actions: {
            Button("Спробувати ще", action: retry)
                .buttonStyle(.borderedProminent)
                .buttonBorderShape(.capsule)
                .tint(AppColor.primary)
        }
    }
}

#Preview("Стани") {
    VStack {
        LoadingView()
        EmptyStateView(systemImage: "shippingbox", title: "На сьогодні маршрутів немає")
        ErrorStateView(message: "Немає підключення до інтернету") {}
    }
}
