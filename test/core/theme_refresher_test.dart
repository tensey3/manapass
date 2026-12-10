import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:testflutter/core/theme/app_theme.dart';
import 'package:testflutter/core/theme/theme_refresher.dart';
import 'package:testflutter/features/settings/data/theme_options.dart';

/// AppColors.primary を読むだけの const な画面（テーマが変わっても自分からは描き直さない）。
class _Probe extends StatelessWidget {
  const _Probe();

  @override
  Widget build(BuildContext context) => Text('色', style: TextStyle(color: AppColors.primary));
}

Widget _app(String themeId) {
  AppColors.usePrimary(themePresetOf(themeId).primary);
  return MaterialApp(
    builder: (context, child) => ThemeRefresher(refreshKey: themeId, child: child!),
    home: const Scaffold(body: _Probe()),
  );
}

void main() {
  tearDown(() => AppColors.usePrimary(themePresetOf('blue').primary));

  testWidgets('テーマカラーを変えると、開いている画面も新しい色になる', (tester) async {
    Color shown() => tester.widget<Text>(find.text('色')).style!.color!;

    await tester.pumpWidget(_app('blue'));
    expect(shown(), themePresetOf('blue').primary);

    await tester.pumpWidget(_app('orange'));
    await tester.pump();
    expect(shown(), themePresetOf('orange').primary);
  });

  test('選べる色はどれも、薄い背景の上の文字が背景より暗い', () {
    for (final p in themePresets) {
      AppColors.usePrimary(p.primary);
      expect(AppColors.menuSelectedText.computeLuminance(), lessThan(AppColors.menuSelectedBg.computeLuminance()),
          reason: p.id);
    }
  });
}
