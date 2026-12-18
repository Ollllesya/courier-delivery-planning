import SwiftUI

struct StopMarkerView: View {
    let marker: StopMarker

    var body: some View {
        StopNumberBadge(number: marker.order, kind: kind, isHighlighted: marker.isNext)
            .background(RoundedRectangle(cornerRadius: Radius.s + 2).fill(AppColor.surface).padding(-2))
            .shadow(color: .black.opacity(0.25), radius: 2, y: 1)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(marker.accessibilityLabel)
    }

    private var kind: StopNumberBadge.Kind {
        switch marker.status {
        case .assigned: .pending
        case .delivered: .delivered
        case .failed: .failed
        }
    }
}

struct DepotMarkerView: View {
    let name: String
    @ScaledMetric(relativeTo: .body) private var side: CGFloat = 32

    var body: some View {
        Image(systemName: "house.fill")
            .font(AppFont.footnote)
            .foregroundStyle(AppColor.onBright)
            .frame(width: side, height: side)
            .background(AppColor.yellow, in: Circle())
            .shadow(color: .black.opacity(0.25), radius: 2, y: 1)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(name)
    }
}
