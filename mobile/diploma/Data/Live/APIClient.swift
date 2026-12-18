import Foundation
import OSLog

struct APIClient: Sendable {
    enum Method: String, Sendable { case get = "GET", post = "POST", patch = "PATCH" }

    private struct ErrorBody: Decodable {
        let code: String?
        let message: String?
    }

    let baseURL: URL
    var session: URLSession = .shared

    func send<Response: Decodable & Sendable>(
        _ method: Method,
        path: String,
        body: (some Encodable)? = nil as String?,
        token: String? = nil,
        unauthorizedError: AppError = .sessionExpired
    ) async throws -> Response {
        let data = try await sendRaw(
            method, path: path, body: body, token: token, unauthorizedError: unauthorizedError
        )
        do {
            return try APICoding.makeDecoder().decode(Response.self, from: data)
        } catch {
            Log.network.error("Помилка розбору відповіді \(path): \(error.localizedDescription)")
            throw AppError.invalidData
        }
    }

    func sendIgnoringResponse(
        _ method: Method,
        path: String,
        token: String? = nil
    ) async throws {
        _ = try await sendRaw(method, path: path, body: nil as String?, token: token, unauthorizedError: .sessionExpired)
    }

    private func sendRaw(
        _ method: Method,
        path: String,
        body: (some Encodable)?,
        token: String?,
        unauthorizedError: AppError
    ) async throws -> Data {
        var request = URLRequest(url: baseURL.appending(path: path))
        request.httpMethod = method.rawValue
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        if let token {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        if let body {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try APICoding.makeEncoder().encode(body)
        }

        let (data, response) = try await perform(request)
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        Log.network.info("\(method.rawValue) \(path) → \(status)")
        if (200..<300).contains(status) { return data }
        let errorBody = try? JSONDecoder().decode(ErrorBody.self, from: data)
        throw Self.error(status: status, body: errorBody, unauthorizedError: unauthorizedError)
    }

    private static func error(status: Int, body: ErrorBody?, unauthorizedError: AppError) -> AppError {
        switch status {
        case 401:
            body?.code == "temporaryPasswordExpired" ? .temporaryPasswordExpired : unauthorizedError
        case 403:
            body?.code == "passwordChangeRequired" ? .passwordChangeRequired : rejected(body)
        case 500...:
            .serverUnavailable
        default:
            rejected(body)
        }
    }

    private static func rejected(_ body: ErrorBody?) -> AppError {
        guard let message = body?.message, !message.isEmpty else { return .invalidData }
        return .rejected(message)
    }

    private func perform(_ request: URLRequest) async throws -> (Data, URLResponse) {
        do {
            return try await session.data(for: request)
        } catch let error as URLError where error.code == .cancelled {
            throw CancellationError()
        } catch {
            throw AppError.from(error)
        }
    }
}
