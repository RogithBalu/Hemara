import 'package:flutter/foundation.dart';
import '../services/hemara_api_service.dart';

class ConsentProvider extends ChangeNotifier {
  final HemaraApiService _api;

  ConsentProvider({required HemaraApiService apiService}) : _api = apiService;

  bool _hasConsented = false;
  String _policyVersion = "1.0";
  String _noticeText = "";
  DateTime? _consentTimestamp;
  bool _isLoading = false;
  String? _errorMessage;

  bool get hasConsented => _hasConsented;
  String get policyVersion => _policyVersion;
  String get noticeText => _noticeText;
  DateTime? get consentTimestamp => _consentTimestamp;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  /// Fetches the real consent status/notice text from the backend. Call
  /// before showing the consent screen so its copy is never stale/hardcoded.
  Future<void> checkStatus(String userId) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final json = await _api.getConsent(userId);
      _hasConsented = json["consented"] as bool? ?? false;
      _policyVersion = json["policy_version"] as String? ?? _policyVersion;
      _noticeText = json["notice_text"] as String? ?? "";
    } catch (e) {
      _errorMessage = e is HemaraApiException
          ? e.message
          : "Couldn't reach the Hemara backend to load the consent notice.";
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> acceptConsent(String userId) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final json = await _api.acceptConsent(userId);
      _hasConsented = json["consented"] as bool? ?? true;
      _policyVersion = json["policy_version"] as String? ?? _policyVersion;
      _noticeText = json["notice_text"] as String? ?? _noticeText;
      _consentTimestamp = DateTime.now();
      return true;
    } catch (e) {
      _errorMessage = e is HemaraApiException
          ? e.message
          : "Couldn't reach the Hemara backend to record consent.";
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
