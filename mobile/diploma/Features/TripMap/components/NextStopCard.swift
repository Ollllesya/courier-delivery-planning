import SwiftUI

struct NextStopCard: View {
    let state: TripMapViewModel.CardState
    let onDetails: () -> Void
    let onNavigate: () -> Void

    var body: some View {
        Group {
            switch state {
            case .nextStop(let card):
                NextStopCardView(
                    order: card.order,
                    address: card.address,
                    subtitle: card.subtitle,
                    isHighPriority: card.isHighPriority,
                    onDetails: onDetails,
                    onNavigate: onNavigate
                )
            case .tripCompleted:
                finished(title: "Усі зупинки цього рейсу завершено")
            case .allCompleted:
                finished(title: "Усі доставки на сьогодні завершено")
            }
        }
        .padding(.horizontal, Spacing.l)
        .padding(.top, Spacing.s)
        .padding(.bottom, Spacing.s)
        .frame(maxWidth: .infinity)
    }

    private func finished(title: LocalizedStringKey) -> some View {
        Label(title, systemImage: "checkmark.circle.fill")
            .font(AppFont.headline)
            .foregroundStyle(AppColor.success)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(Spacing.l)
            .background(AppColor.successBackground, in: RoundedRectangle(cornerRadius: Radius.xl))
    }
}
