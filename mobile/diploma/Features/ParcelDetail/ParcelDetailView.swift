import SwiftUI

struct ParcelDetailView: View {
    @State private var viewModel: ParcelDetailViewModel

    init(
        parcelID: Parcel.ID,
        routeStore: RouteStore,
        router: Router,
        navigationLauncher: NavigationLauncher,
        settings: SettingsStore
    ) {
        _viewModel = State(initialValue: ParcelDetailViewModel(
            parcelID: parcelID,
            routeStore: routeStore,
            router: router,
            navigationLauncher: navigationLauncher,
            settings: settings
        ))
    }

    var body: some View {
        Group {
            if let parcel = viewModel.parcel {
                content(for: parcel)
            } else {
                EmptyStateView(systemImage: "shippingbox", title: "Посилку не знайдено")
            }
        }
        .background(AppColor.screenBackground.ignoresSafeArea())
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .principal) {
                VStack(spacing: 0) {
                    Text(viewModel.subtitle)
                        .font(AppFont.footnote)
                        .foregroundStyle(AppColor.textSecondary)
                    Text(viewModel.title)
                        .font(AppFont.headline.monospacedDigit())
                        .foregroundStyle(AppColor.textPrimary)
                }
                .accessibilityElement(children: .combine)
                .accessibilityAddTraits(.isHeader)
            }
        }
        .noNavigatorAlert(isPresented: $viewModel.isNoNavigatorAlertShown)
        .sheet(item: $viewModel.failureSheet) { sheetModel in
            FailureReasonView(viewModel: sheetModel)
        }
        .sensoryFeedback(.success, trigger: viewModel.successFeedbackCount)
    }

    private func content(for parcel: Parcel) -> some View {
        ScrollView {
            VStack(spacing: Spacing.l) {
                addressCard(parcel)
                detailsCard
                statusSection
            }
            .padding(Spacing.l)
        }
        .safeAreaInset(edge: .bottom) { bottomActions }
    }

    private func addressCard(_ parcel: Parcel) -> some View {
        VStack(alignment: .leading, spacing: Spacing.m) {
            HStack(alignment: .top, spacing: Spacing.m) {
                VStack(alignment: .leading, spacing: Spacing.xs) {
                    Text("Адреса")
                        .font(AppFont.footnote)
                        .foregroundStyle(AppColor.textSecondary)
                    Text(parcel.address)
                        .font(AppFont.display(20, weight: .bold, relativeTo: .title3))
                        .foregroundStyle(AppColor.textPrimary)
                    Text(parcel.city)
                        .font(AppFont.subheadline)
                        .foregroundStyle(AppColor.textSecondary)
                }
                Spacer(minLength: Spacing.s)
                if parcel.priority == .high { PriorityPill() }
            }
            SecondaryButton(title: "Відкрити навігацію", action: viewModel.didTapOpenNavigation)
        }
        .padding(Spacing.l)
        .cardStyle()
    }

    private var detailsCard: some View {
        InfoCard {
            InfoRow(title: "Вага", value: viewModel.weightText)
            Divider().overlay(AppColor.separator)
            InfoRow(title: "Габарити", value: viewModel.dimensionsText)
            Divider().overlay(AppColor.separator)
            InfoRow(title: "Статус", value: viewModel.statusText, valueColor: statusColor)
        }
    }

    @ViewBuilder
    private var statusSection: some View {
        if let banner = viewModel.banner {
            StatusBanner(
                kind: banner.kind,
                title: banner.title,
                message: banner.message,
                actionTitle: "Змінити статус",
                action: viewModel.didTapChangeStatus
            )
        }
        if let message = viewModel.errorMessage {
            StatusBanner(
                kind: .danger,
                title: message,
                actionTitle: "Спробувати ще",
                action: viewModel.didTapRetry
            )
        }
    }

    private var bottomActions: some View {
        VStack(spacing: Spacing.s) {
            if viewModel.isAssigned {
                PrimaryButton(
                    title: "Доставлено",
                    style: .success,
                    isLoading: viewModel.isUpdating,
                    isEnabled: !viewModel.isUpdating,
                    action: viewModel.didTapDelivered
                )
                SecondaryButton(
                    title: "Не вдалося доставити",
                    style: .danger,
                    isEnabled: !viewModel.isUpdating,
                    action: viewModel.didTapFailed
                )
            } else {
                PrimaryButton(
                    title: "До наступної зупинки",
                    isEnabled: !viewModel.isUpdating,
                    action: viewModel.didTapNextStop
                )
            }
        }
        .padding(.horizontal, Spacing.l)
        .padding(.vertical, Spacing.s)
        .background(AppColor.screenBackground)
    }

    private var statusColor: Color {
        switch viewModel.status {
        case .assigned: AppColor.tint
        case .delivered: AppColor.success
        case .failed: AppColor.danger
        }
    }
}

private extension View {
    func cardStyle() -> some View {
        background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.l))
    }
}

#Preview("iPhone SE") {
    NavigationStack {
        ParcelDetailView(
            parcelID: "20485",
            routeStore: PreviewSupport.loadedRouteStore,
            router: Router(),
            navigationLauncher: PreviewSupport.navigationLauncher,
            settings: PreviewSupport.settings
        )
    }
}

#Preview("Темна, великий шрифт") {
    NavigationStack {
        ParcelDetailView(
            parcelID: "20485",
            routeStore: PreviewSupport.loadedRouteStore,
            router: Router(),
            navigationLauncher: PreviewSupport.navigationLauncher,
            settings: PreviewSupport.settings
        )
    }
    .preferredColorScheme(.dark)
    .dynamicTypeSize(.accessibility2)
}
