import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/theme/speakaboo_theme.dart';
import 'package:speakaboo/features/paywall/pass_paywall.dart';

Map<String, dynamic> _plans({bool sandbox = false, Map<String, String> manual = const {}}) => {
      'sandbox_mode': sandbox,
      'recommended_pass': 'pass_30d',
      'manual_payment': manual,
      'passes': [
        {'id': 'pass_30d', 'name': '30', 'duration_days': 30, 'price_bdt': 299, 'description': 'a'},
        {'id': 'pass_60d', 'name': '60', 'duration_days': 60, 'price_bdt': 499, 'description': 'b'},
        {'id': 'pass_90d', 'name': '90', 'duration_days': 90, 'price_bdt': 699, 'description': 'c'},
      ],
    };

Future<void> _open(WidgetTester tester, MockClient client) async {
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  await tester.pumpWidget(MultiProvider(
    providers: [
      Provider<ApiService>.value(value: api),
      ChangeNotifierProvider<AuthProvider>.value(value: AuthProvider(api: api)),
    ],
    child: MaterialApp(theme: SpeakabooTheme.theme, home: const Scaffold(body: PassPaywall())),
  ));
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  testWidgets('shows the three passes with real prices and no countdown', (tester) async {
    await _open(tester, MockClient((_) async => http.Response(jsonEncode(_plans()), 200)));
    expect(find.text('299 BDT'), findsOneWidget);
    expect(find.text('499 BDT'), findsOneWidget);
    expect(find.text('699 BDT'), findsOneWidget);
    expect(find.textContaining('hurry', findRichText: true), findsNothing);
    expect(find.textContaining('Paying in the app is not switched on yet'), findsOneWidget);
  });

  testWidgets('manual payment shows the number, and submitting a TrxID says it is pending review', (tester) async {
    Map<String, dynamic>? sent;
    final client = MockClient((request) async {
      if (request.url.path == '/api/payment/plans') {
        return http.Response(jsonEncode(_plans(manual: {'bkash': '01700000000'})), 200);
      }
      if (request.url.path == '/api/payment/manual-trxid') {
        sent = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response(
            jsonEncode({'success': true, 'status': 'pending_review', 'message': "Thanks! We'll check your payment."}), 200);
      }
      return http.Response('{}', 404);
    });
    await _open(tester, client);
    expect(find.textContaining('01700000000'), findsOneWidget);

    await tester.tap(find.text('499 BDT'));
    await tester.pump();
    await tester.enterText(find.byType(TextField), 'abc12345xyz');
    await tester.tap(find.text('Submit for activation'));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(sent?['purpose'], 'pass_60d');
    expect(sent?['trx_id'], 'abc12345xyz');
    expect(find.textContaining("check your payment"), findsOneWidget);
  });

  testWidgets('a too-short TrxID is rejected before any request', (tester) async {
    var posted = false;
    final client = MockClient((request) async {
      if (request.url.path == '/api/payment/plans') {
        return http.Response(jsonEncode(_plans(manual: {'bkash': '01700000000'})), 200);
      }
      posted = true;
      return http.Response('{}', 200);
    });
    await _open(tester, client);
    await tester.enterText(find.byType(TextField), 'abc');
    await tester.tap(find.text('Submit for activation'));
    await tester.pump();
    expect(posted, isFalse);
    expect(find.textContaining('8+ characters'), findsOneWidget);
  });
}
