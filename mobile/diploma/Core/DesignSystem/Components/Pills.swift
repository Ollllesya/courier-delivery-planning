import SwiftUI

struct StatusPill: View {
    enum Kind { case success, danger, assigned, new, neutral }

    let text: LocalizedStringKey
    let kind: Kind

    var body: some View {
        Text(text)
            .font(AppFont.caption.weight(.bold))
            .foregroundStyle(foreground)
            .padding(.horizontal, Spacing.m)
            .padding(.vertical, Spacing.xs + 1)
            .background(background, in: Capsule())
    }

    private var foreground: Color {
        switch kind {
        case .success: AppColor.success
        case .danger: AppColor.priority
        case .assigned: AppColor.textPrimary
        case .new: AppColor.skyText
        case .neutral: AppColor.textSecondary
        }
    }

    private var background: Color {
        switch kind {
        case .success: AppColor.successBackground
        case .danger: AppColor.priorityBackground
        case .assigned: AppColor.yellowBackground
        case .new: AppColor.skyBackground
        case .neutral: AppColor.separator
        }
    }
}

struct PriorityPill: View {
    var body: some View {
        Text("Високий")
            .font(AppFont.caption.weight(.bold))
            .foregroundStyle(Color.white)
            .padding(.horizontal, Spacing.m)
            .padding(.vertical, Spacing.xs + 1)
            .background(AppColor.accent, in: Capsule())
    }
}

#Preview {
    VStack {
        HStack {
            StatusPill(text: "Доставлено", kind: .success)
            StatusPill(text: "Не вдалося", kind: .danger)
            StatusPill(text: "Призначено", kind: .assigned)
        }
        HStack {
            StatusPill(text: "Нова", kind: .new)
            StatusPill(text: "завершено", kind: .neutral)
            PriorityPill()
        }
    }
    .padding()
}
