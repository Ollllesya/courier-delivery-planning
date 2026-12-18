import SwiftUI

struct StopRow: View {
    let model: StopRowModel
    let action: () -> Void

    @Environment(\.dynamicTypeSize) private var typeSize

    var body: some View {
        Button(action: action) {
            ViewThatFits(in: .horizontal) {
                HStack(alignment: .center, spacing: Spacing.m) {
                    badge
                    texts
                    Spacer(minLength: Spacing.s)
                    pills
                }
                VStack(alignment: .leading, spacing: Spacing.s) {
                    HStack(alignment: .top, spacing: Spacing.m) {
                        badge
                        texts
                    }
                    pills
                }
            }
            .padding(Spacing.l)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.l))
            .opacity(model.status == .delivered ? 0.6 : 1)
            .contentShape(RoundedRectangle(cornerRadius: Radius.l))
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(model.accessibilityLabel)
        .accessibilityHint("Відкрити картку посилки")
        .accessibilityAddTraits(.isButton)
    }

    private var badge: some View {
        StopNumberBadge(number: model.order, kind: badgeKind, isHighlighted: false)
    }

    private var texts: some View {
        VStack(alignment: .leading, spacing: Spacing.xs) {
            Text(model.address)
                .font(AppFont.text(15, weight: .bold, relativeTo: .body))
                .foregroundStyle(AppColor.textPrimary)
                .lineLimit(typeSize.isAccessibilitySize ? nil : 2)
                .multilineTextAlignment(.leading)
            Text(model.subtitle)
                .font(AppFont.footnote.monospacedDigit())
                .foregroundStyle(AppColor.textSecondary)
        }
    }

    @ViewBuilder
    private var pills: some View {
        VStack(alignment: .trailing, spacing: Spacing.xs) {
            if model.isHighPriority { PriorityPill() }
            if let text = model.statusText {
                StatusPill(text: LocalizedStringKey(text), kind: model.status == .delivered ? .success : .danger)
            }
        }
    }

    private var badgeKind: StopNumberBadge.Kind {
        switch model.status {
        case .assigned: .pending
        case .delivered: .delivered
        case .failed: .failed
        }
    }
}
