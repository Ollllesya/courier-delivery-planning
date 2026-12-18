import SwiftUI

struct PrimaryButton: View {
    enum Style { case primary, onColor, success, danger }

    let title: LocalizedStringKey
    var style: Style = .primary
    var systemImage: String?
    var isLoading = false
    var isEnabled = true
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            ZStack {
                Group {
                    if let systemImage {
                        Label(title, systemImage: systemImage)
                    } else {
                        Text(title)
                    }
                }
                .opacity(isLoading ? 0 : 1)
                if isLoading { ProgressView().tint(foreground) }
            }
            .font(AppFont.headline)
            .foregroundStyle(foreground)
            .frame(maxWidth: .infinity, minHeight: Layout.controlHeight)
            .padding(.horizontal, Spacing.l)
            .background(fill, in: Capsule())
            .contentShape(Capsule())
        }
        .disabled(!isEnabled || isLoading)
        .opacity(isEnabled ? 1 : 0.5)
    }

    private var foreground: Color {
        style == .onColor ? AppColor.onBright : AppColor.onAccent
    }

    private var fill: Color {
        switch style {
        case .primary: AppColor.primary
        case .onColor: Color.white
        case .success: AppColor.success
        case .danger: AppColor.danger
        }
    }
}

struct IconCircleButton: View {
    let systemImage: String
    let accessibilityLabel: LocalizedStringKey
    var foreground: Color = AppColor.onBright
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: systemImage)
                .font(AppFont.headline)
                .foregroundStyle(foreground)
                .frame(width: Layout.controlHeight, height: Layout.controlHeight)
                .background(Color.white.opacity(0.28), in: Circle())
                .contentShape(Circle())
        }
        .accessibilityLabel(accessibilityLabel)
    }
}

#Preview {
    VStack(spacing: Spacing.m) {
        PrimaryButton(title: "Увійти") {}
        PrimaryButton(title: "Доставлено", style: .success) {}
        PrimaryButton(title: "Увійти", isLoading: true) {}
        PrimaryButton(title: "Увійти", isEnabled: false) {}
        HStack {
            PrimaryButton(title: "Доставлено", style: .onColor) {}
            IconCircleButton(systemImage: "xmark", accessibilityLabel: "Не вдалося") {}
        }
        .padding()
        .background(AppColor.accent, in: RoundedRectangle(cornerRadius: Radius.xl))
    }
    .padding()
}
