import 'package:flutter_test/flutter_test.dart';
import 'package:hemara_mobile/main.dart';

void main() {
  testWidgets('Hemara app smoke test', (WidgetTester tester) async {
    // Build our app and trigger a frame.
    await tester.pumpWidget(const HemaraApp());

    // App boots into the branded splash screen first.
    expect(find.text('Hemara'), findsOneWidget);

    // Splash auto-advances to the login screen after 1600ms.
    await tester.pump(const Duration(milliseconds: 1700));
    await tester.pump();

    expect(find.text('Welcome Back'), findsOneWidget);
  });
}
