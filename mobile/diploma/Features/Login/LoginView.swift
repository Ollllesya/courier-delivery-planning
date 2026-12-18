import SwiftUI

struct LoginView: View {
    @State private var viewModel: LoginViewModel
    @FocusState private var focusedField: Field?

    private enum Field { case phone, password }

    init(sessionStore: SessionStore) {
        _viewModel = State(initialValue: LoginViewModel(sessionStore: sessionStore))
    }

    var body: some View {
        AuthScaffold(title: String(localized: "Планування доставки"), subtitle: String(localized: "Застосунок кур'єра служби доставки")) {
            EmptyView()
        } content: {
            fields
            loginButton
            Text("Логін і пароль видає диспетчер")
                .font(AppFont.footnote)
                .foregroundStyle(AppColor.textSecondary)
                .frame(maxWidth: .infinity)
                .multilineTextAlignment(.center)
        }
    }

    private var fields: some View {
        VStack(alignment: .leading, spacing: Spacing.l) {
            AppTextFieldContainer(title: "Номер телефону", isFocused: focusedField == .phone) {
                TextField("+380 XX XXX XX XX", text: $viewModel.phone)
                    .keyboardType(.phonePad)
                    .textContentType(.telephoneNumber)
                    .font(AppFont.body.monospacedDigit())
                    .focused($focusedField, equals: .phone)
                    .onChange(of: viewModel.phone, viewModel.didChangePhone)
            }
            AppTextFieldContainer(title: "Пароль", isFocused: focusedField == .password) {
                HStack {
                    passwordInput
                    Button(action: viewModel.didTapTogglePasswordVisibility) {
                        Image(systemName: viewModel.isPasswordVisible ? "eye.slash" : "eye")
                            .foregroundStyle(AppColor.textSecondary)
                            .frame(minWidth: Layout.minTapSize, minHeight: Layout.minTapSize)
                    }
                    .accessibilityLabel(viewModel.isPasswordVisible ? "Сховати пароль" : "Показати пароль")
                }
            }
            if let message = viewModel.errorMessage {
                Text(message)
                    .font(AppFont.footnote)
                    .foregroundStyle(AppColor.danger)
                    .accessibilityAddTraits(.isStaticText)
            }
        }
        .disabled(viewModel.isLoading)
    }

    @ViewBuilder
    private var passwordInput: some View {
        Group {
            if viewModel.isPasswordVisible {
                TextField("Пароль", text: $viewModel.password)
            } else {
                SecureField("Пароль", text: $viewModel.password)
            }
        }
        .textContentType(.password)
        .textInputAutocapitalization(.never)
        .autocorrectionDisabled()
        .focused($focusedField, equals: .password)
        .submitLabel(.go)
        .onSubmit(viewModel.didTapLogin)
    }

    private var loginButton: some View {
        PrimaryButton(
            title: "Увійти",
            isLoading: viewModel.isLoading,
            isEnabled: viewModel.isLoginEnabled || viewModel.isLoading,
            action: viewModel.didTapLogin
        )
    }
}

#Preview("iPhone SE") {
    LoginView(sessionStore: PreviewSupport.sessionStore)
}

#Preview("Темна, великий шрифт") {
    LoginView(sessionStore: PreviewSupport.sessionStore)
        .preferredColorScheme(.dark)
        .dynamicTypeSize(.accessibility2)
}
