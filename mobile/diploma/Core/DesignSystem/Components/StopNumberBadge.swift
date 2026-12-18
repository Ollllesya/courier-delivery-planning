import SwiftUI

struct StopNumberBadge: View {
    enum Kind { case pending, delivered, failed }

    let number: Int
    var kind: Kind = .pending
    var isHighlighted = false

    @ScaledMetric(relativeTo: .body) private var side: CGFloat = 40

    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: Radius.s).fill(background)
            content
        }
        .frame(width: side, height: side)
        .overlay {
            if isHighlighted {
                RoundedRectangle(cornerRadius: Radius.s)
                    .strokeBorder(AppColor.tint, lineWidth: 2)
                    .padding(-3)
            }
        }
        .accessibilityHidden(true)
    }

    @ViewBuilder
    private var content: some View {
        switch kind {
        case .pending:
            Text("\(number)")
                .font(AppFont.display(15, weight: .bold, relativeTo: .subheadline))
                .monospacedDigit()
                .foregroundStyle(AppColor.onBright)
        case .delivered:
            Image(systemName: "checkmark")
                .font(AppFont.subheadline.weight(.bold))
                .foregroundStyle(AppColor.success)
        case .failed:
            Image(systemName: "exclamationmark")
                .font(AppFont.subheadline.weight(.bold))
                .foregroundStyle(AppColor.priority)
        }
    }

    private var background: Color {
        switch kind {
        case .pending: AppColor.yellow
        case .delivered: AppColor.successBackground
        case .failed: AppColor.priorityBackground
        }
    }
}

#Preview {
    HStack(spacing: Spacing.l) {
        StopNumberBadge(number: 1)
        StopNumberBadge(number: 2, isHighlighted: true)
        StopNumberBadge(number: 3, kind: .delivered)
        StopNumberBadge(number: 4, kind: .failed)
    }
    .padding()
}
