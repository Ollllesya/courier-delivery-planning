import SwiftUI

struct StopsListView: View {
    @State private var viewModel: StopsListViewModel
    @Environment(\.dynamicTypeSize) private var typeSize

    init(routeStore: RouteStore, router: Router, navigationLauncher: NavigationLauncher, settings: SettingsStore) {
        _viewModel = State(initialValue: StopsListViewModel(
            routeStore: routeStore,
            router: router,
            navigationLauncher: navigationLauncher,
            settings: settings
        ))
    }

    var body: some View {
        VStack(spacing: 0) {
            if !isHeaderScrolling, viewModel.hasContent {
                header
            }
            content
        }
        .background(AppColor.screenBackground.ignoresSafeArea())
        .toolbar(.hidden, for: .navigationBar)
        .sheet(item: $viewModel.failureSheet) { sheetModel in
            FailureReasonView(viewModel: sheetModel)
        }
        .noNavigatorAlert(isPresented: $viewModel.isNoNavigatorAlertShown)
        .sensoryFeedback(.success, trigger: viewModel.successFeedbackCount)
        .task { await viewModel.onAppear() }
    }

    private var isHeaderScrolling: Bool {
        typeSize.isAccessibilitySize && viewModel.hasContent
    }

    private var header: some View {
        ProgressHeader(
            dayTitle: viewModel.dayTitle,
            greeting: viewModel.greeting,
            initials: viewModel.initials,
            delivered: viewModel.deliveredCount,
            total: viewModel.totalCount,
            fraction: viewModel.progressFraction,
            caption: viewModel.progressCaption
        )
    }

    @ViewBuilder
    private var content: some View {
        switch viewModel.screenState {
        case .loading:
            LoadingView()
        case .failed(let message):
            ErrorStateView(message: message, retry: viewModel.didTapRetry)
        case .empty:
            EmptyStateView(systemImage: "shippingbox", title: "На сьогодні маршрутів немає")
        case .content:
            list
        }
    }

    private var list: some View {
        ScrollView {
            if isHeaderScrolling { header }
            VStack(spacing: Spacing.m) {
                if let message = viewModel.errorMessage {
                    StatusBanner(kind: .danger, title: message, actionTitle: "Спробувати ще", action: viewModel.didTapDelivered)
                }
                nextStop
                ForEach(viewModel.sections) { section in
                    TripHeader(section: section)
                    ForEach(section.rows) { row in
                        StopRow(model: row) { viewModel.didSelect(row) }
                            .id(row.id)
                    }
                }
            }
            .padding(.horizontal, Spacing.l)
            .padding(.top, Spacing.l)
            .padding(.bottom, Spacing.xl)
        }
        .refreshable { await viewModel.refresh() }
    }

    @ViewBuilder
    private var nextStop: some View {
        if let card = viewModel.nextStopCard {
            NextStopCardView(
                order: card.order,
                address: card.address,
                subtitle: card.subtitle,
                isHighPriority: card.isHighPriority,
                isBusy: viewModel.isUpdating,
                onDeliver: viewModel.didTapDelivered,
                onFail: viewModel.didTapFailed,
                onNavigate: viewModel.didTapNavigation
            )
            .onTapGesture { viewModel.didTapNextStopDetails() }
        } else {
            Label("Усі доставки завершено", systemImage: "checkmark.circle.fill")
                .font(AppFont.headline)
                .foregroundStyle(AppColor.success)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(Spacing.l)
                .background(AppColor.successBackground, in: RoundedRectangle(cornerRadius: Radius.xl))
        }
    }
}

#Preview("iPhone SE") {
    NavigationStack {
        StopsListView(
            routeStore: PreviewSupport.routeStore,
            router: Router(),
            navigationLauncher: PreviewSupport.navigationLauncher,
            settings: PreviewSupport.settings
        )
    }
}

#Preview("Темна, великий шрифт") {
    NavigationStack {
        StopsListView(
            routeStore: PreviewSupport.routeStore,
            router: Router(),
            navigationLauncher: PreviewSupport.navigationLauncher,
            settings: PreviewSupport.settings
        )
    }
    .preferredColorScheme(.dark)
    .dynamicTypeSize(.accessibility2)
}
