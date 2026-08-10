/// Financial User Profile representation matching Hemara schema
class UserProfile {
  final String userId;
  final int age;
  final String ageBracket;
  final String incomeBracket;
  final double monthlySalary;
  final double monthlyExpenses;
  final int dependentsCount;
  final double existingHealthCoverLakhs;
  final String riskAppetite; // conservative, moderate, aggressive
  final double emergencyFundAmount;

  UserProfile({
    required this.userId,
    required this.age,
    required this.ageBracket,
    required this.incomeBracket,
    required this.monthlySalary,
    required this.monthlyExpenses,
    required this.dependentsCount,
    required this.existingHealthCoverLakhs,
    required this.riskAppetite,
    required this.emergencyFundAmount,
  });

  double get disposableIncome =>
      (monthlySalary - monthlyExpenses).clamp(0, double.infinity);

  factory UserProfile.defaultDemoUser() {
    return UserProfile(
      userId: "user_demo_01",
      age: 29,
      ageBracket: "26-35",
      incomeBracket: "₹50,000–₹1,00,000",
      monthlySalary: 70000,
      monthlyExpenses: 13900,
      dependentsCount: 1,
      existingHealthCoverLakhs: 3.0,
      riskAppetite: "moderate",
      emergencyFundAmount: 15000,
    );
  }

  UserProfile copyWith({
    String? userId,
    int? age,
    String? ageBracket,
    String? incomeBracket,
    double? monthlySalary,
    double? monthlyExpenses,
    int? dependentsCount,
    double? existingHealthCoverLakhs,
    String? riskAppetite,
    double? emergencyFundAmount,
  }) {
    return UserProfile(
      userId: userId ?? this.userId,
      age: age ?? this.age,
      ageBracket: ageBracket ?? this.ageBracket,
      incomeBracket: incomeBracket ?? this.incomeBracket,
      monthlySalary: monthlySalary ?? this.monthlySalary,
      monthlyExpenses: monthlyExpenses ?? this.monthlyExpenses,
      dependentsCount: dependentsCount ?? this.dependentsCount,
      existingHealthCoverLakhs:
          existingHealthCoverLakhs ?? this.existingHealthCoverLakhs,
      riskAppetite: riskAppetite ?? this.riskAppetite,
      emergencyFundAmount: emergencyFundAmount ?? this.emergencyFundAmount,
    );
  }
}
