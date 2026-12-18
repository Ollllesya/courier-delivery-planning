import SwiftUI

struct LogoMark: View {
    var side: CGFloat = 48

    var body: some View {
        Canvas { context, size in
            let k = size.width / 40
            func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x * k, y: y * k) }
            context.fill(
                Path(roundedRect: CGRect(origin: .zero, size: size), cornerRadius: 12 * k),
                with: .color(AppColor.accent)
            )
            var route = Path()
            route.move(to: point(9, 30))
            route.addLine(to: point(17, 16))
            route.addLine(to: point(24, 25))
            route.addLine(to: point(31, 11))
            context.stroke(route, with: .color(AppColor.yellow),
                           style: StrokeStyle(lineWidth: 4 * k, lineCap: .round, lineJoin: .round))
            context.fill(
                Path(ellipseIn: CGRect(x: 26.5 * k, y: 6.5 * k, width: 9 * k, height: 9 * k)),
                with: .color(Color(red: 0.07, green: 0.216, blue: 0.165))
            )
        }
        .frame(width: side, height: side)
        .accessibilityHidden(true)
    }
}

struct AuthScaffold<Trailing: View, Content: View>: View {
    let title: String
    var subtitle: String?
    @ViewBuilder let trailing: Trailing
    @ViewBuilder let content: Content

    var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                hero
                card
                    .padding(.horizontal, Spacing.l)
                    .padding(.top, -Spacing.xl)
                    .padding(.bottom, Spacing.xxl)
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .scrollBounceBehavior(.basedOnSize)
        .background(alignment: .top) {
            ZStack(alignment: .top) {
                AppColor.screenBackground
                AppColor.primary.frame(height: 320)
            }
            .ignoresSafeArea()
        }
    }

    private var hero: some View {
        VStack(alignment: .leading, spacing: Spacing.m) {
            HStack {
                LogoMark()
                Spacer(minLength: Spacing.s)
                trailing
            }
            Text(title)
                .font(AppFont.display(28, weight: .bold, relativeTo: .title))
                .foregroundStyle(AppColor.onAccent)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityAddTraits(.isHeader)
            if let subtitle {
                Text(subtitle)
                    .font(AppFont.subheadline)
                    .foregroundStyle(Color(red: 0.725, green: 0.78, blue: 0.745))
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .padding(.horizontal, Spacing.xl)
        .padding(.top, Spacing.l)
        .padding(.bottom, Spacing.xxxl + Spacing.s)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(AppColor.primary.ignoresSafeArea(edges: .top))
    }

    private var card: some View {
        VStack(alignment: .leading, spacing: Spacing.xl) { content }
            .padding(Spacing.xl)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(AppColor.surface, in: RoundedRectangle(cornerRadius: Radius.xl))
    }
}

struct YellowHint: View {
    let text: String

    var body: some View {
        Label {
            Text(text)
                .font(AppFont.subheadline.weight(.semibold))
                .foregroundStyle(AppColor.textPrimary)
                .fixedSize(horizontal: false, vertical: true)
        } icon: {
            Image(systemName: "key.fill").foregroundStyle(AppColor.textPrimary)
        }
        .padding(Spacing.l)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(AppColor.yellowBackground, in: RoundedRectangle(cornerRadius: Radius.m))
        .overlay(RoundedRectangle(cornerRadius: Radius.m).strokeBorder(AppColor.yellow, lineWidth: 1.5))
    }
}
