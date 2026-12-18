import SwiftUI

struct FailureReasonView: View {
    @Bindable var viewModel: FailureReasonViewModel

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: Spacing.m) {
                    Text("Оберіть причину")
                        .font(AppFont.display(16, weight: .medium, relativeTo: .headline))
                        .foregroundStyle(AppColor.textPrimary)
                    ForEach(viewModel.reasons, id: \.self) { reason in
                        reasonRow(reason)
                    }
                    commentField
                    if let message = viewModel.errorMessage {
                        Text(message)
                            .font(AppFont.footnote)
                            .foregroundStyle(AppColor.danger)
                    }
                }
                .padding(Spacing.l)
            }
            .scrollDismissesKeyboard(.interactively)
            .background(AppColor.screenBackground.ignoresSafeArea())
            .safeAreaInset(edge: .bottom) { actions }
            .navigationTitle("Не вдалося доставити")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    VStack(spacing: 0) {
                        Text(viewModel.subtitle)
                            .font(AppFont.footnote)
                            .foregroundStyle(AppColor.textSecondary)
                        Text("Не вдалося доставити")
                            .font(AppFont.headline)
                    }
                    .accessibilityElement(children: .combine)
                    .accessibilityAddTraits(.isHeader)
                }
            }
        }
        .interactiveDismissDisabled(viewModel.isLoading)
    }

    private func reasonRow(_ reason: FailureReason) -> some View {
        let isSelected = viewModel.selectedReason == reason
        return Button { viewModel.didSelect(reason) } label: {
            HStack(spacing: Spacing.m) {
                Image(systemName: isSelected ? "largecircle.fill.circle" : "circle")
                    .foregroundStyle(isSelected ? AppColor.tint : AppColor.textSecondary)
                Text(reason.title)
                    .font(AppFont.body)
                    .foregroundStyle(AppColor.textPrimary)
                    .multilineTextAlignment(.leading)
                Spacer(minLength: 0)
            }
            .padding(.horizontal, Spacing.l)
            .frame(maxWidth: .infinity, minHeight: Layout.controlHeight, alignment: .leading)
            .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.l))
            .overlay(
                RoundedRectangle(cornerRadius: Radius.l)
                    .strokeBorder(isSelected ? AppColor.tint : Color.clear, lineWidth: 2)
            )
        }
        .buttonStyle(.plain)
        .disabled(viewModel.isLoading)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    private var commentField: some View {
        VStack(alignment: .trailing, spacing: Spacing.xs) {
            AppTextFieldContainer(title: LocalizedStringKey(viewModel.commentTitle)) {
                TextEditor(text: $viewModel.comment)
                    .scrollContentBackground(.hidden)
                    .frame(minHeight: 90)
                    .padding(.vertical, Spacing.xs)
                    .disabled(viewModel.isLoading)
            }
            Text(viewModel.counterText)
                .font(AppFont.caption.monospacedDigit())
                .foregroundStyle(AppColor.textSecondary)
        }
        .padding(.top, Spacing.xs)
    }

    private var actions: some View {
        VStack(spacing: Spacing.s) {
            PrimaryButton(
                title: "Підтвердити",
                style: .danger,
                isLoading: viewModel.isLoading,
                isEnabled: viewModel.isConfirmEnabled || viewModel.isLoading,
                action: viewModel.didTapConfirm
            )
            Button("Скасувати", action: viewModel.didTapCancel)
                .font(AppFont.headline)
                .foregroundStyle(AppColor.textSecondary)
                .frame(maxWidth: .infinity, minHeight: Layout.minTapSize)
                .disabled(viewModel.isLoading)
        }
        .padding(.horizontal, Spacing.l)
        .padding(.vertical, Spacing.s)
        .background(AppColor.screenBackground)
    }
}

#Preview {
    FailureReasonView(
        viewModel: FailureReasonViewModel(parcelID: "20485", routeStore: PreviewSupport.routeStore) {}
    )
}
