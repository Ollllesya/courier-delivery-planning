import SwiftUI

struct StatusBanner: View {
    enum Kind { case success, danger }

    let kind: Kind
    let title: String
    var message: String?
    var actionTitle: LocalizedStringKey?
    var action: (() -> Void)?

    var body: some View {
        VStack(alignment: .leading, spacing: Spacing.xs) {
            Text(title)
                .font(AppFont.headline)
            if let message {
                Text(message)
                    .font(AppFont.subheadline)
            }
            if let actionTitle, let action {
                Button(action: action) {
                    Text(actionTitle)
                        .font(AppFont.subheadline.weight(.bold))
                        .padding(.horizontal, Spacing.l)
                        .frame(minHeight: Layout.minTapSize)
                        .overlay(Capsule().strokeBorder(foreground, lineWidth: 1.5))
                        .contentShape(Capsule())
                }
                .padding(.top, Spacing.xs)
            }
        }
        .foregroundStyle(foreground)
        .padding(Spacing.l)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(background, in: RoundedRectangle(cornerRadius: Radius.l))
        .accessibilityElement(children: .contain)
    }

    private var foreground: Color { kind == .success ? AppColor.success : AppColor.danger }
    private var background: Color { kind == .success ? AppColor.successBackground : AppColor.dangerBackground }
}

#Preview {
    VStack {
        StatusBanner(kind: .success, title: "Посилку доставлено",
                     message: "Диспетчер бачить новий статус", actionTitle: "Змінити статус") {}
        StatusBanner(kind: .danger, title: "Не вдалося", message: "Причина: отримувач відмовився")
    }
    .padding()
}
