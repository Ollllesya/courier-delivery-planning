import SwiftUI

struct ProfileView: View {
    @State private var viewModel: ProfileViewModel
    private let sessionStore: SessionStore
    @Environment(\.dynamicTypeSize) private var typeSize

    init(
        routeStore: RouteStore,
        sessionStore: SessionStore,
        settings: SettingsStore,
        navigationLauncher: NavigationLauncher
    ) {
        self.sessionStore = sessionStore
        _viewModel = State(initialValue: ProfileViewModel(
            routeStore: routeStore,
            sessionStore: sessionStore,
            settings: settings,
            navigationLauncher: navigationLauncher
        ))
    }

    var body: some View {
        ScrollView {
            if isScrolling { header }
            VStack(alignment: .leading, spacing: Spacing.l) {
                Text(viewModel.sectionTitle)
                    .font(AppFont.display(16, weight: .medium, relativeTo: .headline))
                    .foregroundStyle(AppColor.textPrimary)
                    .accessibilityAddTraits(.isHeader)
                tiles
                infoCard
                if isScrolling { logoutButton }
            }
            .padding(Spacing.l)
        }
        .safeAreaInset(edge: .top, spacing: 0) { if !isScrolling { header } }
        .safeAreaInset(edge: .bottom, spacing: 0) { if !isScrolling { logoutButton } }
        .background(AppColor.screenBackground.ignoresSafeArea())
        .task { await viewModel.onAppear() }
        .confirmationDialog(
            "Підтвердьте вихід",
            isPresented: $viewModel.isLogoutConfirmationPresented,
            titleVisibility: .visible
        ) {
            Button("Вийти", role: .destructive, action: viewModel.didConfirmLogout)
            Button("Скасувати", role: .cancel) {}
        }
        .sheet(isPresented: $viewModel.isChangePasswordPresented) {
            ChangePasswordView(mode: .profile, sessionStore: sessionStore)
        }
    }

    private var isScrolling: Bool { typeSize.isAccessibilitySize }

    private var header: some View {
        HStack(spacing: Spacing.m) {
            AvatarView(initials: viewModel.initials, size: 60)
            VStack(alignment: .leading, spacing: Spacing.s) {
                Text(viewModel.fullName)
                    .font(AppFont.display(20, weight: .bold, relativeTo: .title3))
                    .foregroundStyle(AppColor.onAccent)
                    .fixedSize(horizontal: false, vertical: true)
                HStack(spacing: Spacing.s) {
                    CourierTypeBadge(type: viewModel.courierType, title: viewModel.typeTitle)
                    Text(viewModel.phoneText)
                        .font(AppFont.footnote.monospacedDigit())
                        .foregroundStyle(Color.white.opacity(0.8))
                }
            }
            Spacer(minLength: 0)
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
        .accessibilityElement(children: .combine)
    }

    private var tiles: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: Spacing.m) { tileContent }
            VStack(spacing: Spacing.m) { tileContent }
        }
    }

    @ViewBuilder
    private var tileContent: some View {
        StatTile(value: viewModel.deliveredText, title: "Доставлено", valueColor: AppColor.success)
        StatTile(value: viewModel.failedText, title: "Не вдалося", valueColor: AppColor.danger)
        StatTile(value: viewModel.remainingText, title: "Залишилось")
    }

    private var infoCard: some View {
        InfoCard {
            InfoRow(title: "Рейсів на день", value: viewModel.tripsCountText)
            Divider().overlay(AppColor.separator)
            InfoRow(title: "Поточний рейс", value: viewModel.currentTripText)
            Divider().overlay(AppColor.separator)
            InfoRow(title: "Зміна", value: viewModel.shiftText)
            Divider().overlay(AppColor.separator)
            navigatorRow
            Divider().overlay(AppColor.separator)
            changePasswordRow
        }
    }

    private var navigatorRow: some View {
        Menu {
            ForEach(viewModel.navigatorOptions) { option in
                Button {
                    viewModel.didSelectNavigator(option.app)
                } label: {
                    if option.isSelected {
                        Label(option.title, systemImage: "checkmark")
                    } else {
                        Text(option.title)
                    }
                }
                .disabled(!option.isEnabled)
            }
        } label: {
            InfoRow(title: "Навігатор", value: viewModel.selectedNavigatorTitle + " ›", valueColor: AppColor.tint)
                .frame(minHeight: Layout.minTapSize)
        }
        .accessibilityHint("Обрати навігатор")
    }

    private var changePasswordRow: some View {
        Button(action: viewModel.didTapChangePassword) {
            InfoRow(title: "Пароль", value: "Змінити пароль ›", valueColor: AppColor.tint)
                .frame(minHeight: Layout.minTapSize)
        }
        .buttonStyle(.plain)
        .accessibilityHint("Відкрити екран зміни пароля")
    }

    private var logoutButton: some View {
        SecondaryButton(title: "Вийти з облікового запису", style: .danger, action: viewModel.didTapLogout)
            .padding(.horizontal, Spacing.l)
            .padding(.vertical, Spacing.s)
            .background(AppColor.screenBackground)
    }
}

#Preview("iPhone SE") {
    ProfileView(
        routeStore: PreviewSupport.routeStore,
        sessionStore: PreviewSupport.sessionStore,
        settings: PreviewSupport.settings,
        navigationLauncher: PreviewSupport.navigationLauncher
    )
}

#Preview("Темна, великий шрифт") {
    ProfileView(
        routeStore: PreviewSupport.routeStore,
        sessionStore: PreviewSupport.sessionStore,
        settings: PreviewSupport.settings,
        navigationLauncher: PreviewSupport.navigationLauncher
    )
    .preferredColorScheme(.dark)
    .dynamicTypeSize(.accessibility2)
}
