import SwiftUI

struct NextStopCardView: View {
    let order: Int
    let address: String
    let subtitle: String
    let isHighPriority: Bool
    var isBusy = false
    var onDeliver: (() -> Void)?
    var onFail: (() -> Void)?
    var onDetails: (() -> Void)?
    let onNavigate: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: Spacing.m) {
            HStack(spacing: Spacing.s) {
                Text("НАСТУПНА · №\(order)")
                    .font(AppFont.caption.weight(.heavy))
                    .tracking(0.6)
                    .foregroundStyle(AppColor.onBright)
                Spacer(minLength: 0)
                if isHighPriority {
                    Text("Високий пріоритет")
                        .font(AppFont.caption.weight(.bold))
                        .foregroundStyle(AppColor.onBright)
                        .padding(.horizontal, Spacing.m)
                        .padding(.vertical, Spacing.xs)
                        .background(Color.white.opacity(0.9), in: Capsule())
                }
            }
            Text(address)
                .font(AppFont.display(21, weight: .bold, relativeTo: .title2))
                .foregroundStyle(Color.white)
                .multilineTextAlignment(.leading)
                .fixedSize(horizontal: false, vertical: true)
            Text(subtitle)
                .font(AppFont.subheadline.weight(.semibold).monospacedDigit())
                .foregroundStyle(AppColor.onBright)
            ViewThatFits(in: .horizontal) {
                HStack(spacing: Spacing.s) { actions }
                VStack(spacing: Spacing.s) { actions }
            }
            .padding(.top, Spacing.xs)
        }
        .padding(Spacing.xl)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(AppColor.accent, in: RoundedRectangle(cornerRadius: Radius.xl))
        .accessibilityElement(children: .contain)
    }

    @ViewBuilder
    private var actions: some View {
        if let onDeliver {
            PrimaryButton(title: "Доставлено", style: .onColor, isLoading: isBusy, isEnabled: !isBusy, action: onDeliver)
        }
        if let onDetails {
            PrimaryButton(title: "Деталі", style: .onColor, action: onDetails)
        }
        HStack(spacing: Spacing.s) {
            if let onFail {
                IconCircleButton(systemImage: "xmark", accessibilityLabel: "Не вдалося доставити", action: onFail)
                    .disabled(isBusy)
            }
            IconCircleButton(systemImage: "location.fill", accessibilityLabel: "Навігація", action: onNavigate)
        }
    }
}

#Preview {
    NextStopCardView(
        order: 7, address: "вул. Хрещатик, 22", subtitle: "№ 20485 · 2,4 кг · 40×30×20 см",
        isHighPriority: true, onDeliver: {}, onFail: {}, onNavigate: {}
    )
    .padding()
    .background(AppColor.screenBackground)
}
