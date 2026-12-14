import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:testflutter/features/settings/providers/settings_controller.dart';
import 'package:testflutter/features/settings/widgets/language_sheet.dart';

/// 言語のシートを開く（size = 画面の大きさ）
Future<void> openSheet(WidgetTester tester, Size size) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  SharedPreferences.setMockInitialValues({});
  final container = ProviderContainer();
  addTearDown(container.dispose);
  await container.read(settingsProvider.future);
  await tester.pumpWidget(UncontrolledProviderScope(
    container: container,
    child: MaterialApp(
      home: Consumer(
        builder: (context, ref, _) => Scaffold(
          body: TextButton(onPressed: () => showLanguageSheet(context, ref), child: const Text('open')),
        ),
      ),
    ),
  ));
  await tester.tap(find.text('open'));
  await tester.pumpAndSettle();
}

void main() {
  // PC のブラウザのような横長で低い画面：前は下がはみ出して Español が切れていた
  testWidgets('横長で低い画面でも、はみ出さずに全部の言語を選べる', (tester) async {
    await openSheet(tester, const Size(1280, 590));
    expect(tester.takeException(), isNull);
    for (final name in languageNames.values) {
      await tester.scrollUntilVisible(find.text(name), 50, scrollable: find.byType(Scrollable).last);
      expect(find.text(name), findsOneWidget);
    }
  });

  testWidgets('スマホの画面では、シートは中身の高さのまま', (tester) async {
    await openSheet(tester, const Size(390, 844));
    expect(tester.takeException(), isNull);
    for (final name in languageNames.values) {
      expect(tester.getRect(find.text(name)).bottom, lessThan(844));
    }
  });
}
