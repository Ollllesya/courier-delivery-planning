import Foundation

extension CoordinateDTO {
    var domain: Coordinate { Coordinate(latitude: lat, longitude: lng) }
}

extension CourierDTO {
    var domain: Courier { Courier(id: id.value, fullName: fullName, phone: phone, type: type) }
}

extension ParcelDTO {
    var domain: Parcel {
        Parcel(
            id: id,
            address: address,
            city: city,
            coordinate: coordinate.domain,
            weightKg: weightKg,
            dimensionsCm: Dimensions(
                length: Int(dimensionsCm.length.rounded()),
                width: Int(dimensionsCm.width.rounded()),
                height: Int(dimensionsCm.height.rounded())
            ),
            priority: priority,
            status: status,
            failureReason: failureReason,
            failureComment: failureComment
        )
    }
}

extension DayPlanDTO {
    func toDomain() throws -> DayPlan {
        guard let day = KyivCalendar.startOfDay(date),
              let start = KyivCalendar.date(day: date, time: shiftStart),
              let end = KyivCalendar.date(day: date, time: shiftEnd)
        else { throw AppError.invalidData }
        return DayPlan(
            date: day,
            courier: courier.domain,
            depot: Depot(name: depot.name, coordinate: depot.coordinate.domain),
            shiftStart: start,
            shiftEnd: end,
            trips: trips.map { trip in
                Trip(
                    id: trip.id.value,
                    number: trip.number,
                    stops: trip.stops.map { Stop(id: $0.id.value, order: $0.order, parcel: $0.parcel.domain) },
                    path: trip.path?.map { $0.domain }
                )
            }
        )
    }
}

extension LoginResponseDTO {
    func toSession() throws -> AuthSession {
        guard let courier else {
            throw AppError.rejected(String(localized: "Цей застосунок призначений для кур'єрів"))
        }
        return AuthSession(accessToken: accessToken, courier: courier.domain, mustChangePassword: mustChangePassword)
    }
}
