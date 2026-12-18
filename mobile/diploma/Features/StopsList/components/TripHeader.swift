import SwiftUI

struct TripHeader: View {
    let section: TripSectionModel

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(section.title)
                .font(AppFont.display(16, weight: .medium, relativeTo: .headline))
                .foregroundStyle(AppColor.textPrimary)
            Spacer(minLength: Spacing.s)
            Text(section.statusText)
                .font(AppFont.footnote.weight(.semibold))
                .foregroundStyle(color)
                .multilineTextAlignment(.trailing)
        }
        .padding(.horizontal, Spacing.xs)
        .padding(.top, Spacing.m)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(.isHeader)
    }

    private var color: Color {
        switch section.status {
        case .completed: AppColor.success
        case .current: AppColor.tint
        case .upcoming: AppColor.textSecondary
        }
    }
}
