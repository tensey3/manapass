import 'package:flutter/material.dart';

import '../../../core/theme/app_theme.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 進捗画面で使う色。
abstract final class ProgressStyle {
  static Color get ink => AppColors.pick(0xFF374151, 0xFFD5DDE8);
  static Color get muted => AppColors.pick(0xFF8C97A8, 0xFF93A0B4);
  // テーマカラーに合わせる
  static Color get blue => AppColors.primary;
  static Color get lightBlue => AppColors.menuSelectedBorder;
  static Color get line => AppColors.pick(0xFFEDF0F5, 0xFF2B3B52);
  static Color get track => AppColors.pick(0xFFF0F3F8, 0xFF24344A);
  static const green = Color(0xFF32C451);
  static const orange = Color(0xFFF59E0B);
  static const red = Color(0xFFFF5252);

  /// 正答率の色：70%以上は緑、50%以上はオレンジ、それより下は赤。
  static Color forAccuracy(int percent) => percent >= 70 ? green : (percent >= 50 ? orange : red);
}

/// 白い（ダークでは紺色の）カード（影つき）。
class Surface extends StatelessWidget {
  const Surface({required this.child, this.padding = const EdgeInsets.all(20), super.key});

  final Widget child;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: padding,
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(18),
          boxShadow: [BoxShadow(color: AppColors.pick(0x10000000, 0x33000000), blurRadius: 16, offset: const Offset(0, 5))],
        ),
        child: child,
      );
}

/// 各まとまりの見出し（例：今週の学習時間）。
class SectionTitle extends StatelessWidget {
  const SectionTitle(this.title, {super.key});

  final String title;

  @override
  Widget build(BuildContext context) =>
      Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800));
}

/// 分を「2時間40分」「45分」「2時間」のように表示する。
String formatMinutes(int minutes) {
  final h = minutes ~/ 60, m = minutes % 60;
  if (h == 0) return tr('{m}分', {'m': m});
  return m == 0 ? tr('{h}時間', {'h': h}) : tr('{h}時間{m}分', {'h': h, 'm': m});
}
