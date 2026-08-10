import 'dart:convert';
import 'package:http/http.dart' as http;

/// Thrown for any non-2xx response or network failure, carrying a
/// human-readable message the UI can show directly.
class HemaraApiException implements Exception {
  final String message;
  final int? statusCode;

  HemaraApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

/// HTTP client for the Hemara FastAPI backend (`hemara/api.py`).
///
/// Base URL assumes `adb reverse tcp:8731 tcp:8731` for a USB-connected
/// physical device (so `127.0.0.1` on the phone reaches the dev machine's
/// server) — this is a local-dev convenience, not a production config.
class HemaraApiService {
  final String baseUrl;

  HemaraApiService({this.baseUrl = "http://127.0.0.1:8731"});

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse("$baseUrl$path").replace(queryParameters: query);

  Map<String, dynamic> _decodeObject(http.Response res) {
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw _errorFor(res);
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  List<dynamic> _decodeList(http.Response res) {
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw _errorFor(res);
    }
    return jsonDecode(res.body) as List<dynamic>;
  }

  HemaraApiException _errorFor(http.Response res) {
    String detail = "Request failed (${res.statusCode}).";
    try {
      final body = jsonDecode(res.body);
      if (body is Map && body["detail"] != null) {
        detail = body["detail"].toString();
      }
    } catch (_) {
      // Body wasn't JSON — keep the generic message.
    }
    return HemaraApiException(detail, statusCode: res.statusCode);
  }

  Future<T> _guard<T>(Future<T> Function() call) async {
    try {
      return await call();
    } on HemaraApiException {
      rethrow;
    } catch (e) {
      throw HemaraApiException(
        "Couldn't reach the Hemara backend at $baseUrl. Is the server running?",
      );
    }
  }

  // ---------------------------------------------------------------------
  // Consent
  // ---------------------------------------------------------------------

  Future<Map<String, dynamic>> getConsent(String userId) => _guard(() async {
        final res = await http.get(_uri("/users/$userId/consent"));
        return _decodeObject(res);
      });

  Future<Map<String, dynamic>> acceptConsent(String userId) => _guard(() async {
        final res = await http.post(_uri("/users/$userId/consent/accept"));
        return _decodeObject(res);
      });

  // ---------------------------------------------------------------------
  // Profile
  // ---------------------------------------------------------------------

  Future<Map<String, dynamic>> putProfile(
    String userId,
    Map<String, dynamic> fields,
  ) =>
      _guard(() async {
        final res = await http.put(
          _uri("/users/$userId"),
          headers: {"Content-Type": "application/json"},
          body: jsonEncode(fields),
        );
        return _decodeObject(res);
      });

  Future<List<dynamic>> getTransactions(String userId) => _guard(() async {
        final res = await http.get(_uri("/users/$userId/transactions"));
        return _decodeList(res);
      });

  // ---------------------------------------------------------------------
  // Chat
  // ---------------------------------------------------------------------

  Future<Map<String, dynamic>> chatTurn(
    String userId,
    String message, {
    String? sessionId,
  }) =>
      _guard(() async {
        final res = await http.post(
          _uri("/chat/turn"),
          headers: {"Content-Type": "application/json"},
          body: jsonEncode({
            "user_id": userId,
            "message": message,
            "session_id": sessionId,
          }),
        );
        return _decodeObject(res);
      });

  Future<Map<String, dynamic>> chatConfirm(
    String userId,
    String sessionId, {
    required bool confirm,
  }) =>
      _guard(() async {
        final res = await http.post(
          _uri("/chat/confirm"),
          headers: {"Content-Type": "application/json"},
          body: jsonEncode({
            "session_id": sessionId,
            "user_id": userId,
            "decision": confirm ? "confirm" : "reject",
          }),
        );
        return _decodeObject(res);
      });

  // ---------------------------------------------------------------------
  // Audit
  // ---------------------------------------------------------------------

  Future<List<dynamic>> getAudit(String userId, {int limit = 50}) =>
      _guard(() async {
        final res = await http.get(
          _uri("/users/$userId/audit", {"limit": "$limit"}),
        );
        return _decodeList(res);
      });
}
