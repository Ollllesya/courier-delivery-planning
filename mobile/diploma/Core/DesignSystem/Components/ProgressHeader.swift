import SwiftUI

struct ProgressHeader: View {
    let dayTitle: String
    let greeting: String
    let initials: String
    let delivered: Int
    let total: Int
    let fraction: Double
    let caption: String

    var body: some View {
        VStack(alignment: .leading, spacing: Spacing.l) {
            HStack(alignment: .top, spacing: Spacing.m) {
                VStack(alignment: .leading, spacing: Spacing.xs) {
                    Text(dayTitle)
                        .font(AppFont.footnote.weight(.semibold))
                        .foregroundStyle(Color.white.opacity(0.7))
                    Text(greeting)
                        .font(AppFont.title2)
                        .foregroundStyle(AppColor.onAccent)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityAddTraits(.isHeader)
                }
                Spacer(minLength: Spacing.s)
                AvatarView(initials: initials)
            }
            if total > 0 {
                HStack(spacing: Spacing.m) {
                    ProgressRing(delivered: delivered, total: total, fraction: fraction)
                    Text(caption)
                        .font(AppFont.subheadline.weight(.semibold))
                        .foregroundStyle(Color.white.opacity(0.85))
                    Spacer(minLength: 0)
                }
                .accessibilityElement(children: .ignore)
                .accessibilityLabel("Доставлено \(delivered) з \(total). \(caption)")
            }
        }
        .padding(.horizontal, Spacing.xl)
        .padding(.top, Spacing.m)
        .padding(.bottom, Spacing.xxl)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            UnevenRoundedRectangle(bottomLeadingRadius: Radius.header, bottomTrailingRadius: Radius.header)
                .fill(AppColor.primary)
                .ignoresSafeArea(edges: .top)
        )
    }
}

struct ProgressRing: View {
    let delivered: Int
    let total: Int
    let fraction: Double

    @ScaledMetric(relativeTo: .body) private var diameter: CGFloat = 64

    var body: some View {
        ZStack {
            Circle().stroke(Color.white.opacity(0.18), lineWidth: 7)
            Circle()
                .trim(from: 0, to: min(max(fraction, 0), 1))
                .stroke(AppColor.yellow, style: StrokeStyle(lineWidth: 7, lineCap: .round))
                .rotationEffect(.degrees(-90))
            Text("\(delivered)/\(total)")
                .font(AppFont.text(14, weight: .heavy, relativeTo: .subheadline))
                .monospacedDigit()
                .foregroundStyle(AppColor.onAccent)
                .minimumScaleFactor(0.6)
                .lineLimit(1)
                .padding(Spacing.s + 2)
        }
        .frame(width: diameter, height: diameter)
        .accessibilityHidden(true)
    }
}

#Preview {
    ProgressHeader(dayTitle: "Середа, 14 листопада", greeting: "Привіт, Марія!", initials: "МК",
                   delivered: 6, total: 14, fraction: 6.0 / 14, caption: "доставлено · рейс 2 з 3")
        .background(AppColor.screenBackground)
}
