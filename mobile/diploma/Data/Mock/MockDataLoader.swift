import Foundation
import OSLog

enum MockDataLoader {
    static func loadDayPlanDTO(bundle: Bundle = .main) throws -> DayPlanDTO {
        guard let url = bundle.url(forResource: "mock_day_plan", withExtension: "json") else {
            Log.network.error("mock_day_plan.json не знайдено в бандлі")
            throw AppError.invalidData
        }
        do {
            return try APICoding.makeDecoder().decode(DayPlanDTO.self, from: Data(contentsOf: url))
        } catch {
            Log.network.error("Не вдалося розібрати mock_day_plan.json: \(error.localizedDescription)")
            throw AppError.invalidData
        }
    }
}
