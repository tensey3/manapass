import 'package:flutter/material.dart';

import 'app_theme.dart';

/// 中の画面を、ダークモードでもいつもライトで表示する（ログイン・新規登録の画面）。
/// 選んだフォントはそのまま使い、文字の色だけライトに戻す。
class AlwaysLight extends StatelessWidget {
  const AlwaysLight({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final current = Theme.of(context);
    if (current.brightness == Brightness.light) return child;
    final light = AppTheme.light;
    final ink = light.textTheme.bodyMedium?.color;
    return Theme(
      data: light.copyWith(textTheme: current.textTheme.apply(bodyColor: ink, displayColor: ink)),
      child: child,
    );
  }
}
