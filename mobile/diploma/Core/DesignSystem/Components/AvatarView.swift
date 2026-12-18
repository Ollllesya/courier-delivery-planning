import SwiftUI

struct AvatarView: View {
    let initials: String
    @ScaledMetric private var diameter: CGFloat

    init(initials: String, size: CGFloat = 44) {
        self.initials = initials
        _diameter = ScaledMetric(wrappedValue: size, relativeTo: .body)
    }

    var body: some View {
        Text(initials)
            .font(AppFont.text(14, weight: .heavy, relativeTo: .subheadline))
            .foregroundStyle(AppColor.onBright)
            .frame(width: diameter, height: diameter)
            .background(AppColor.sky, in: Circle())
            .accessibilityHidden(true)
    }
}

#Preview {
    AvatarView(initials: "МК").padding()
}
