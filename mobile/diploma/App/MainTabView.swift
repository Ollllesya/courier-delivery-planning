import SwiftUI

struct MainTabView: View {
    @Environment(AppContainer.self) private var container
    @State private var parcelsRouter = Router()
    @State private var mapRouter = Router()
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        TabView {
            NavigationStack(path: $parcelsRouter.path) {
                StopsListView(
                    routeStore: container.routeStore,
                    router: parcelsRouter,
                    navigationLauncher: container.navigationLauncher,
                    settings: container.settingsStore
                )
                    .navigationDestination(for: Route.self) { destination($0, router: parcelsRouter) }
            }
            .tabItem { Label("Посилки", systemImage: "list.bullet") }

            NavigationStack(path: $mapRouter.path) {
                TripMapView(
                    routeStore: container.routeStore,
                    router: mapRouter,
                    locationService: container.locationService,
                    navigationLauncher: container.navigationLauncher,
                    settings: container.settingsStore
                )
                .navigationDestination(for: Route.self) { destination($0, router: mapRouter) }
            }
            .tabItem { Label("Карта", systemImage: "map") }

            ProfileView(
                routeStore: container.routeStore,
                sessionStore: container.sessionStore,
                settings: container.settingsStore,
                navigationLauncher: container.navigationLauncher
            )
                .tabItem { Label("Профіль", systemImage: "person") }
        }
        .tint(AppColor.tint)
        .overlay(alignment: .top) { passwordChangedNotice }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { Task { await container.routeStore.refresh() } }
        }
    }

    @ViewBuilder
    private var passwordChangedNotice: some View {
        if container.sessionStore.isPasswordChangedNoticeVisible {
            StatusBanner(kind: .success, title: String(localized: "Пароль змінено"))
                .padding(.horizontal, Spacing.l)
                .transition(.move(edge: .top).combined(with: .opacity))
                .task {
                    try? await Task.sleep(for: .seconds(3))
                    container.sessionStore.dismissPasswordChangedNotice()
                }
        }
    }

    @ViewBuilder
    private func destination(_ route: Route, router: Router) -> some View {
        switch route {
        case .parcel(let id):
            ParcelDetailView(
                parcelID: id,
                routeStore: container.routeStore,
                router: router,
                navigationLauncher: container.navigationLauncher,
                settings: container.settingsStore
            )
            .id(id)
        }
    }
}

#Preview {
    MainTabView()
        .environment(AppContainer())
}
