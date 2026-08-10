enum MessageSender { user, agent }

enum RecommendationType {
  none,
  budgetSip,
  mutualFundCompare,
  insuranceGap,
  fullPlan,
  expenseAnomaly,
}

enum ConfirmationStatus { none, pending, confirmed, declined }

class ReasoningTrace {
  final String agentName;
  final String explanation;

  ReasoningTrace({required this.agentName, required this.explanation});
}

class FundComparisonItem {
  final String category;
  final String fundName;
  final double returnPct;
  final double illustrativeSipAmount;
  final double projectedValue;
  final double investedAmount;

  FundComparisonItem({
    required this.category,
    required this.fundName,
    required this.returnPct,
    required this.illustrativeSipAmount,
    required this.projectedValue,
    required this.investedAmount,
  });
}

class InsurancePlanItem {
  final String planName;
  final String insurerName;
  final String planType;
  final double coverLakhs;
  final double annualPremium;
  final bool isSynthetic;

  InsurancePlanItem({
    required this.planName,
    required this.insurerName,
    required this.planType,
    required this.coverLakhs,
    required this.annualPremium,
    this.isSynthetic = true,
  });
}

class RecommendationPayload {
  final RecommendationType type;
  final String title;
  final String summaryText;
  
  // SIP Range details
  final double? sipMinAmount;
  final double? sipMaxAmount;
  final String? sipPercentageRange;

  // Fund Comparison
  final List<FundComparisonItem>? fundComparisons;

  // Insurance Gap
  final double? recommendedCoverLakhs;
  final double? existingCoverLakhs;
  final double? coverageGapLakhs;
  final List<InsurancePlanItem>? sampleInsurancePlans;

  // Guardrails & Audit
  final List<String> guardrailFlags;
  final List<ReasoningTrace> reasoningTraces;
  final String disclaimerText;

  // Backend session tracking — set when this payload is awaiting
  // confirm/decline via POST /chat/confirm; null once resolved or for
  // payloads that never needed confirmation (e.g. log_expense).
  final String? sessionId;

  RecommendationPayload({
    required this.type,
    required this.title,
    required this.summaryText,
    this.sipMinAmount,
    this.sipMaxAmount,
    this.sipPercentageRange,
    this.fundComparisons,
    this.recommendedCoverLakhs,
    this.existingCoverLakhs,
    this.coverageGapLakhs,
    this.sampleInsurancePlans,
    this.guardrailFlags = const [],
    this.reasoningTraces = const [],
    required this.disclaimerText,
    this.sessionId,
  });
}

class ChatMessage {
  final String id;
  final MessageSender sender;
  final String text;
  final DateTime timestamp;
  final RecommendationPayload? recommendation;
  ConfirmationStatus confirmationStatus;

  ChatMessage({
    required this.id,
    required this.sender,
    required this.text,
    required this.timestamp,
    this.recommendation,
    this.confirmationStatus = ConfirmationStatus.none,
  });
}
