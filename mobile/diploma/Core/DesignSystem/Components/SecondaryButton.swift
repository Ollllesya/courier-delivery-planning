import SwiftUI

struct SecondaryButton: View {
    enum Style { case neutral, danger }

    let title: LocalizedStringKey
    var style: Style = .neutral
    var isEnabled = true
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(AppFont.headline)
                .foregroundStyle(tint)
                .frame(maxWidth: .infinity, minHeight: Layout.controlHeight)
                .padding(.horizontal, Spacing.l)
                .background(AppColor.surface, in: Capsule())
                .overlay(Capsule().strokeBorder(tint, lineWidth: 1.5))
                .contentShape(Capsule())
        }
        .disabled(!isEnabled)
        .opacity(isEnabled ? 1 : 0.5)
    }

    private var tint: Color {
        switch style {
        case .neutral: AppColor.tint
        case .danger: AppColor.danger
        }
    }
}

#Preview {
    VStack(spacing: Spacing.m) {
        SecondaryButton(title: "Змінити статус") {}
        SecondaryButton(title: "Не вдалося доставити", style: .danger) {}
    }
    .padding()
}
