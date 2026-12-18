import SwiftUI

struct ChangePasswordView: View {
    @State private var viewModel: ChangePasswordViewModel
    @Environment(\.dismiss) private var dismiss

    init(mode: ChangePasswordViewModel.Mode, sessionStore: SessionStore) {
        _viewModel = State(initialValue: ChangePasswordViewModel(mode: mode, sessionStore: sessionStore))
    }

    @FocusState private var focused: Field?
    private enum Field { case current, new, confirmation }

    var body: some View {
        AuthScaffold(title: viewModel.title, subtitle: nil) {
            topAction
        } content: {
            if viewModel.mode == .firstLogin {
                YellowHint(text: viewModel.explanation)
            } else {
                Text(viewModel.explanation)
                    .font(AppFont.subheadline)
                    .foregroundStyle(AppColor.textSecondary)
            }
            fields
            rulesList
            if let message = viewModel.errorMessage {
                Text(message)
                    .font(AppFont.footnote)
                    .foregroundStyle(AppColor.danger)
            }
            PrimaryButton(
                title: "Зберегти пароль",
                isLoading: viewModel.isLoading,
                isEnabled: viewModel.isSaveEnabled || viewModel.isLoading,
                action: viewModel.didTapSave
            )
        }
        .onChange(of: viewModel.successCount) { dismiss() }
    }

    @ViewBuilder
    private var topAction: some View {
        switch viewModel.mode {
        case .firstLogin:
            Button("Вийти", action: viewModel.didTapLogout)
                .font(AppFont.subheadline.weight(.bold))
                .foregroundStyle(AppColor.onAccent)
                .frame(minHeight: Layout.minTapSize)
        case .profile:
            Button("Скасувати") { dismiss() }
                .font(AppFont.subheadline.weight(.bold))
                .foregroundStyle(AppColor.onAccent)
                .frame(minHeight: Layout.minTapSize)
        }
    }

    private var fields: some View {
        VStack(alignment: .leading, spacing: Spacing.l) {
            if viewModel.needsCurrentPassword {
                AppTextFieldContainer(title: "Поточний пароль", isFocused: focused == .current) {
                    passwordField("Поточний пароль", text: $viewModel.currentPassword, contentType: .password)
                        .focused($focused, equals: .current)
                }
            }
            AppTextFieldContainer(title: "Новий пароль", isFocused: focused == .new) {
                HStack {
                    passwordField("Новий пароль", text: $viewModel.newPassword, contentType: .newPassword)
                        .focused($focused, equals: .new)
                    visibilityButton
                }
            }
            AppTextFieldContainer(title: "Повторіть пароль", isFocused: focused == .confirmation) {
                passwordField("Повторіть пароль", text: $viewModel.confirmation, contentType: .newPassword)
                    .focused($focused, equals: .confirmation)
            }
        }
        .disabled(viewModel.isLoading)
    }

    private func passwordField(
        _ placeholder: LocalizedStringKey,
        text: Binding<String>,
        contentType: UITextContentType
    ) -> some View {
        Group {
            if viewModel.isPasswordVisible {
                TextField(placeholder, text: text)
            } else {
                SecureField(placeholder, text: text)
            }
        }
        .textContentType(contentType)
        .textInputAutocapitalization(.never)
        .autocorrectionDisabled()
    }

    private var visibilityButton: some View {
        Button(action: viewModel.didTapTogglePasswordVisibility) {
            Image(systemName: viewModel.isPasswordVisible ? "eye.slash" : "eye")
                .foregroundStyle(AppColor.textSecondary)
                .frame(minWidth: Layout.minTapSize, minHeight: Layout.minTapSize)
        }
        .accessibilityLabel(viewModel.isPasswordVisible ? "Сховати пароль" : "Показати пароль")
    }

    private var rulesList: some View {
        VStack(alignment: .leading, spacing: Spacing.s) {
            ForEach(viewModel.rules) { rule in
                Label {
                    Text(rule.title)
                        .font(AppFont.subheadline)
                        .foregroundStyle(rule.isSatisfied ? AppColor.success : AppColor.textSecondary)
                } icon: {
                    Image(systemName: rule.isSatisfied ? "checkmark.circle.fill" : "circle")
                        .foregroundStyle(rule.isSatisfied ? AppColor.success : AppColor.textSecondary)
                }
                .accessibilityElement(children: .combine)
                .accessibilityValue(rule.isSatisfied ? "виконано" : "не виконано")
            }
        }
    }
}

#Preview("Перший вхід") {
    ChangePasswordView(mode: .firstLogin, sessionStore: PreviewSupport.sessionStore)
}

#Preview("З профілю, темна, великий шрифт") {
    ChangePasswordView(mode: .profile, sessionStore: PreviewSupport.sessionStore)
        .preferredColorScheme(.dark)
        .dynamicTypeSize(.accessibility2)
}
