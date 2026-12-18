import SwiftUI

struct StatTile: View {
    let value: String
    let title: LocalizedStringKey
    var valueColor: Color = AppColor.textPrimary

    var body: some View {
        VStack(spacing: Spacing.xs) {
            Text(value)
                .font(AppFont.display(24, weight: .bold, relativeTo: .title2))
                .monospacedDigit()
                .foregroundStyle(valueColor)
            Text(title)
                .font(AppFont.footnote)
                .foregroundStyle(AppColor.textSecondary)
                .multilineTextAlignment(.center)
        }
        .padding(Spacing.m)
        .frame(maxWidth: .infinity)
        .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.l))
        .accessibilityElement(children: .combine)
    }
}

#Preview {
    HStack {
        StatTile(value: "10", title: "Доставлено", valueColor: AppColor.success)
        StatTile(value: "1", title: "Не вдалося", valueColor: AppColor.danger)
        StatTile(value: "3", title: "Залишилось")
    }
    .padding()
}
