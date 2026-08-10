import 'package:flutter/foundation.dart';
import '../models/chat_message.dart';
import '../models/user_profile.dart';
import '../services/hemara_api_service.dart';

class ChatProvider extends ChangeNotifier {
  final HemaraApiService _api;
  UserProfile _userProfile = UserProfile.defaultDemoUser();
  final List<ChatMessage> _messages = [];
  bool _isProcessing = false;

  ChatProvider({required HemaraApiService apiService}) : _api = apiService {
    _initDemoConversation();
  }

  UserProfile get userProfile => _userProfile;
  List<ChatMessage> get messages => List.unmodifiable(_messages);
  bool get isProcessing => _isProcessing;

  /// Fallback disclaimer used only if a backend response has none (offline
  /// demo conversation, or an error). Live recommendations use the real
  /// disclaimer text the backend's compliance wrapper appended.
  static const String standingDisclaimer =
      "Hemara provides informational, educational output only. It is not a SEBI-registered investment adviser or an IRDAI-licensed insurance intermediary, and nothing shown here is personalized financial advice. Figures are illustrative ranges and not a directive recommendation.";

  void updateUserProfile(UserProfile newProfile) {
    _userProfile = newProfile;
    notifyListeners();
  }

  void _initDemoConversation() {
    _messages.add(
      ChatMessage(
        id: "msg_welcome",
        sender: MessageSender.agent,
        text:
            "Welcome to Hemara. I am your multi-agent financial intelligence assistant. I can help calculate an informational SIP range, compare mutual fund categories, estimate health cover gaps, or check expense logs.",
        timestamp: DateTime.now().subtract(const Duration(minutes: 5)),
      ),
    );
  }

  String _newId() => "msg_${DateTime.now().microsecondsSinceEpoch}";

  Future<void> sendMessage(String text) async {
    if (text.trim().isEmpty) return;

    _messages.add(
      ChatMessage(
        id: _newId(),
        sender: MessageSender.user,
        text: text,
        timestamp: DateTime.now(),
      ),
    );
    _isProcessing = true;
    notifyListeners();

    try {
      final json = await _api.chatTurn(_userProfile.userId, text);
      final status = json["status"] as String?;
      final card = json["card"] as Map<String, dynamic>?;
      final prompt = json["confirmation_prompt"] as Map<String, dynamic>?;
      final sessionId = json["session_id"] as String?;

      RecommendationPayload? payload;
      String responseText;

      if (status == "pending_confirmation" && card != null) {
        payload = _mapCardToPayload(card, sessionId: sessionId);
        responseText = prompt?["message"] as String? ??
            "Review the recommendation below. Confirm to save it, or decline.";
      } else {
        responseText = card?["text"] as String? ??
            "I have logged your query. You can ask for a 'full plan', 'sip budget', 'fund comparison', or log an expense.";
      }

      _messages.add(
        ChatMessage(
          id: _newId(),
          sender: MessageSender.agent,
          text: responseText,
          timestamp: DateTime.now(),
          recommendation: payload,
          confirmationStatus:
              payload != null ? ConfirmationStatus.pending : ConfirmationStatus.none,
        ),
      );
    } catch (e) {
      _messages.add(
        ChatMessage(
          id: _newId(),
          sender: MessageSender.agent,
          text: _errorText(e),
          timestamp: DateTime.now(),
        ),
      );
    } finally {
      _isProcessing = false;
      notifyListeners();
    }
  }

  Future<void> confirmRecommendation(String messageId) =>
      _resolveRecommendation(messageId, confirm: true);

  Future<void> declineRecommendation(String messageId) =>
      _resolveRecommendation(messageId, confirm: false);

  Future<void> _resolveRecommendation(String messageId, {required bool confirm}) async {
    final index = _messages.indexWhere((m) => m.id == messageId);
    if (index == -1) return;
    final sessionId = _messages[index].recommendation?.sessionId;
    if (sessionId == null) return;

    _isProcessing = true;
    notifyListeners();

    try {
      await _api.chatConfirm(_userProfile.userId, sessionId, confirm: confirm);
      _messages[index].confirmationStatus =
          confirm ? ConfirmationStatus.confirmed : ConfirmationStatus.declined;
      _messages.add(
        ChatMessage(
          id: _newId(),
          sender: MessageSender.agent,
          text: confirm
              ? "✓ Recommendation acknowledged & saved to audit log. No automated transactions or locks were executed."
              : "Action declined. The plan has been dismissed.",
          timestamp: DateTime.now(),
        ),
      );
    } catch (e) {
      _messages.add(
        ChatMessage(
          id: _newId(),
          sender: MessageSender.agent,
          text: _errorText(e),
          timestamp: DateTime.now(),
        ),
      );
    } finally {
      _isProcessing = false;
      notifyListeners();
    }
  }

  // ---------------------------------------------------------------------
  // Standalone payload fetchers — same `/chat/turn` endpoint as the chat
  // flow, just without appending a `ChatMessage`. Used by Dashboard's quick
  // actions and the standalone Fund Comparison / Insurance Analysis
  // screens so they don't need to fake a chat turn to get a payload.
  // ---------------------------------------------------------------------

  Future<RecommendationPayload?> buildFullPlanPayload() =>
      _fetchStandalonePayload("give me a full plan");

  Future<RecommendationPayload?> buildSipBudgetPayload() =>
      _fetchStandalonePayload("what is my sip budget");

  Future<RecommendationPayload?> buildFundComparisonPayload() =>
      _fetchStandalonePayload("compare mutual funds");

  Future<RecommendationPayload?> buildInsuranceGapPayload() =>
      _fetchStandalonePayload("estimate insurance gap");

  Future<RecommendationPayload?> _fetchStandalonePayload(String message) async {
    final json = await _api.chatTurn(_userProfile.userId, message);
    final card = json["card"] as Map<String, dynamic>?;
    if (json["status"] == "pending_confirmation" && card != null) {
      return _mapCardToPayload(card, sessionId: json["session_id"] as String?);
    }
    return null;
  }

  // ---------------------------------------------------------------------
  // card (JSON) -> RecommendationPayload mapping, per API_CONTRACT.md §3.
  // ---------------------------------------------------------------------

  RecommendationPayload _mapCardToPayload(Map<String, dynamic> card, {String? sessionId}) {
    final intent = card["intent"] as String? ?? "general";
    final budget = card["budget_result"] as Map<String, dynamic>?;
    final fund = card["fund_result"] as Map<String, dynamic>?;
    final insurance = card["insurance_result"] as Map<String, dynamic>?;
    final rawText = card["text"] as String? ?? "";

    return RecommendationPayload(
      type: _typeForIntent(intent),
      title: _titleForIntent(intent),
      summaryText: _stripDisclaimer(rawText),
      sipMinAmount: _sipRange(budget, 0),
      sipMaxAmount: _sipRange(budget, 1),
      sipPercentageRange: budget?["rule"] as String?,
      fundComparisons: _mapFundComparisons(fund),
      recommendedCoverLakhs: (insurance?["needed_cover_lakh"] as num?)?.toDouble(),
      existingCoverLakhs: (insurance?["existing_cover_lakh"] as num?)?.toDouble(),
      coverageGapLakhs: (insurance?["gap_lakh"] as num?)?.toDouble(),
      sampleInsurancePlans: _mapInsurancePlans(insurance),
      guardrailFlags:
          (card["guardrail_flags"] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      reasoningTraces: (card["reasoning_trace"] as List<dynamic>? ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return ReasoningTrace(
          agentName: m["node"] as String? ?? "",
          explanation: m["summary"] as String? ?? "",
        );
      }).toList(),
      disclaimerText: _extractDisclaimer(rawText),
      sessionId: sessionId,
    );
  }

  double? _sipRange(Map<String, dynamic>? budget, int index) {
    final range = budget?["suggested_sip_range"] as List<dynamic>?;
    if (range == null || range.length <= index) return null;
    return (range[index] as num).toDouble();
  }

  List<FundComparisonItem>? _mapFundComparisons(Map<String, dynamic>? fund) {
    final comparisons = fund?["comparisons"] as List<dynamic>?;
    if (comparisons == null) return null;
    return comparisons.map((c) {
      final m = c as Map<String, dynamic>;
      final projection = m["illustrative_sip_projection"] as Map<String, dynamic>?;
      return FundComparisonItem(
        category: m["category"] as String? ?? "",
        fundName: m["scheme_name"] as String? ?? "",
        returnPct: (m["period_return_percent"] as num?)?.toDouble() ?? 0,
        illustrativeSipAmount: (fund?["sip_amount_used"] as num?)?.toDouble() ?? 0,
        investedAmount: (projection?["invested"] as num?)?.toDouble() ?? 0,
        projectedValue: (projection?["current_value"] as num?)?.toDouble() ?? 0,
      );
    }).toList();
  }

  List<InsurancePlanItem>? _mapInsurancePlans(Map<String, dynamic>? insurance) {
    final plans = insurance?["sample_plans"] as List<dynamic>?;
    if (plans == null) return null;
    return plans.map((p) {
      final m = p as Map<String, dynamic>;
      return InsurancePlanItem(
        planName: m["plan_name"] as String? ?? "",
        insurerName: m["insurer"] as String? ?? "",
        planType: m["type"] as String? ?? "",
        coverLakhs: (m["cover_lakh"] as num?)?.toDouble() ?? 0,
        annualPremium: (m["premium_annual"] as num?)?.toDouble() ?? 0,
        isSynthetic: true,
      );
    }).toList();
  }

  String _titleForIntent(String intent) {
    switch (intent) {
      case "full_plan":
        return "Hemara Financial Intelligence Summary";
      case "budget_advice":
        return "Informational SIP Budget Range";
      case "fund_advice":
        return "Mutual Fund Category Comparison";
      case "insurance_advice":
        return "Health Cover Gap Estimation";
      default:
        return "Hemara Recommendation";
    }
  }

  RecommendationType _typeForIntent(String intent) {
    switch (intent) {
      case "budget_advice":
        return RecommendationType.budgetSip;
      case "fund_advice":
        return RecommendationType.mutualFundCompare;
      case "insurance_advice":
        return RecommendationType.insuranceGap;
      case "full_plan":
        return RecommendationType.fullPlan;
      default:
        return RecommendationType.none;
    }
  }

  static const String _disclaimerSeparator = "\n\n---\n";

  String _stripDisclaimer(String text) {
    final idx = text.indexOf(_disclaimerSeparator);
    return idx == -1 ? text : text.substring(0, idx).trim();
  }

  String _extractDisclaimer(String text) {
    final idx = text.indexOf(_disclaimerSeparator);
    if (idx == -1) return standingDisclaimer;
    return text.substring(idx + _disclaimerSeparator.length).trim();
  }

  String _errorText(Object e) {
    if (e is HemaraApiException) return "⚠ ${e.message}";
    return "⚠ Something went wrong talking to the Hemara backend.";
  }
}
