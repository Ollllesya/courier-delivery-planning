import SwiftUI

struct CourierTypeBadge: View {
    let type: CourierType?
    let title: String

    var body: some View {
        Label(title, systemImage: symbol)
            .font(AppFont.caption.weight(.bold))
            .foregroundStyle(foreground)
            .padding(.horizontal, Spacing.m)
            .padding(.vertical, Spacing.xs + 1)
            .background(background, in: Capsule())
    }

    private var symbol: String {
        switch type {
        case .car, .none: "car.fill"
        case .bike: "bicycle"
        case .walk: "figure.walk"
        }
    }

    private var foreground: Color {
        switch type {
        case .car, .none: AppColor.onAccent
        case .bike, .walk: AppColor.onBright
        }
    }

    private var background: Color {
        switch type {
        case .car, .none: Color.white.opacity(0.18)
        case .bike: AppColor.accent
        case .walk: AppColor.sky
        }
    }
}
