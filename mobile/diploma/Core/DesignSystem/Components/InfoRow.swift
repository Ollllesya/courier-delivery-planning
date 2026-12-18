import SwiftUI

struct InfoRow: View {
    let title: LocalizedStringKey
    let value: String
    var valueColor: Color = AppColor.textPrimary

    var body: some View {
        ViewThatFits(in: .horizontal) {
            HStack {
                titleText
                Spacer(minLength: Spacing.m)
                valueText
            }
            VStack(alignment: .leading, spacing: Spacing.xs) {
                titleText
                valueText
            }
        }
        .padding(.vertical, Spacing.s)
        .accessibilityElement(children: .combine)
    }

    private var titleText: some View {
        Text(title)
            .font(AppFont.subheadline)
            .foregroundStyle(AppColor.textSecondary)
    }

    private var valueText: some View {
        Text(value)
            .font(AppFont.subheadline.weight(.bold))
            .foregroundStyle(valueColor)
            .multilineTextAlignment(.trailing)
    }
}

struct InfoCard<Content: View>: View {
    @ViewBuilder let content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 0) { content }
            .padding(.horizontal, Spacing.l)
            .padding(.vertical, Spacing.xs)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.l))
    }
}

#Preview {
    InfoCard {
        InfoRow(title: "Вага", value: "22,0 кг")
        Divider().overlay(AppColor.separator)
        InfoRow(title: "Габарити", value: "40×30×20 см")
    }
    .padding()
    .background(AppColor.screenBackground)
}
