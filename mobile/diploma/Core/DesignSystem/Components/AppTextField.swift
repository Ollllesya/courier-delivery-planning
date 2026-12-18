import SwiftUI

struct AppTextFieldContainer<Content: View>: View {
    let title: LocalizedStringKey
    var isFocused = false
    @ViewBuilder let content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: Spacing.s) {
            Text(title)
                .font(AppFont.footnote.weight(.semibold))
                .foregroundStyle(AppColor.textPrimary)
            content
                .padding(.horizontal, Spacing.l)
                .frame(minHeight: Layout.controlHeight)
                .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.m))
                .overlay(
                    RoundedRectangle(cornerRadius: Radius.m)
                        .strokeBorder(isFocused ? AppColor.tint : AppColor.borderStrong, lineWidth: isFocused ? 2 : 1.5)
                )
        }
    }
}
