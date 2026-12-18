import MapKit
import SwiftUI

struct TripMapView: View {
    @State private var viewModel: TripMapViewModel
    @State private var camera: MapCameraPosition = .automatic

    init(
        routeStore: RouteStore,
        router: Router,
        locationService: LocationService,
        navigationLauncher: NavigationLauncher,
        settings: SettingsStore
    ) {
        _viewModel = State(initialValue: TripMapViewModel(
            routeStore: routeStore,
            router: router,
            locationService: locationService,
            navigationLauncher: navigationLauncher,
            settings: settings
        ))
    }

    var body: some View {
        Group {
            switch viewModel.screenState {
            case .loading:
                LoadingView()
            case .failed(let message):
                ErrorStateView(message: message, retry: viewModel.didTapRetry)
            case .empty:
                EmptyStateView(systemImage: "map", title: "На сьогодні маршрутів немає")
            case .content:
                map
            }
        }
        .background(AppColor.screenBackground.ignoresSafeArea())
        .toolbar(.hidden, for: .navigationBar)
        .noNavigatorAlert(isPresented: $viewModel.isNoNavigatorAlertShown)
        .task { await viewModel.onAppear() }
    }

    private var map: some View {
        Map(position: $camera) {
            if let depot = viewModel.depotCoordinate {
                Annotation("", coordinate: depot) { DepotMarkerView(name: viewModel.depotName) }
            }
            ForEach(Array(viewModel.otherRoutes.enumerated()), id: \.offset) { _, coordinates in
                MapPolyline(coordinates: coordinates)
                    .stroke(Color.gray.opacity(0.55), style: StrokeStyle(lineWidth: 3, dash: [6, 5]))
            }
            MapPolyline(coordinates: viewModel.routeCoordinates)
                .stroke(AppColor.accent, lineWidth: 5)
            ForEach(viewModel.markers) { marker in
                Annotation("", coordinate: marker.coordinate) { StopMarkerView(marker: marker) }
            }
            UserAnnotation()
        }
        .mapControls {
            MapUserLocationButton()
            MapCompass()
        }
        .overlay(alignment: .topLeading) { tripMenu }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            NextStopCard(
                state: viewModel.cardState,
                onDetails: viewModel.didTapDetails,
                onNavigate: viewModel.didTapNavigation
            )
        }
        .task(id: viewModel.cameraKey) {
            withAnimation { camera = .fitting(viewModel.cameraCoordinates) }
        }
    }

    private var tripMenu: some View {
        Menu {
            ForEach(viewModel.tripOptions) { option in
                Button {
                    viewModel.didSelectTrip(option.id)
                } label: {
                    if option.isSelected {
                        Label(option.title, systemImage: "checkmark")
                    } else {
                        Text(option.title)
                    }
                }
            }
        } label: {
            Label(viewModel.tripMenuTitle, systemImage: "chevron.down")
                .labelStyle(.titleAndIcon)
                .font(AppFont.subheadline.weight(.bold))
                .foregroundStyle(AppColor.textPrimary)
                .padding(.horizontal, Spacing.l)
                .frame(minHeight: Layout.minTapSize)
                .background(AppColor.surface, in: Capsule())
        }
        .padding(Spacing.l)
        .accessibilityHint("Обрати рейс")
    }
}

private extension MapCameraPosition {
    static func fitting(_ coordinates: [Coordinate]) -> MapCameraPosition {
        let points = coordinates.map { MKMapPoint($0.clLocation) }
        guard let first = points.first else { return .automatic }
        let rect = points.dropFirst().reduce(MKMapRect(origin: first, size: MKMapSize())) {
            $0.union(MKMapRect(origin: $1, size: MKMapSize()))
        }
        let minSide = 3000.0
        let dx = max(rect.width * 0.25, (minSide - rect.width) / 2)
        let dy = max(rect.height * 0.25, (minSide - rect.height) / 2)
        let padded = rect.insetBy(dx: -dx, dy: -dy)
        return .rect(MKMapRect(x: padded.minX, y: padded.minY, width: padded.width, height: padded.height + dy * 0.6))
    }
}

#Preview("iPhone SE") {
    TripMapView(
        routeStore: PreviewSupport.routeStore,
        router: Router(),
        locationService: PreviewSupport.locationService,
        navigationLauncher: PreviewSupport.navigationLauncher,
        settings: PreviewSupport.settings
    )
}
