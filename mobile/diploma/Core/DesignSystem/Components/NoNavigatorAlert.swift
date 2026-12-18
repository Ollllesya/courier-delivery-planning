import SwiftUI

extension View {
    func noNavigatorAlert(isPresented: Binding<Bool>) -> some View {
        alert("Немає навігатора", isPresented: isPresented) {
            Button("Зрозуміло", role: .cancel) {}
        } message: {
            Text("Для відображення маршруту встановіть Apple Maps або Google Maps")
        }
    }
}
