import SwiftUI

struct RootView: View {
    @Environment(AppContainer.self) private var container

    var body: some View {
        if container.sessionStore.isAuthenticated {
            MainTabView()
        } else if container.sessionStore.pendingPasswordChange != nil {
            ChangePasswordView(mode: .firstLogin, sessionStore: container.sessionStore)
        } else {
            LoginView(sessionStore: container.sessionStore)
        }
    }
}
