import 'package:flutter/material.dart';

/// 色はそれぞれの画面が AppColors から読むので、テーマカラーが変わったら
/// 開いている画面をすべて描き直して新しい色にする（入力中の内容や画面の位置はそのまま）。
/// 表示の言語やモード（ライト・ダーク）が変わったときも同じように描き直す。
class ThemeRefresher extends StatefulWidget {
  const ThemeRefresher({super.key, required this.refreshKey, required this.child});

  final String refreshKey; // テーマカラーと言語とモード
  final Widget child;

  @override
  State<ThemeRefresher> createState() => ThemeRefresherState();
}

class ThemeRefresherState extends State<ThemeRefresher> {
  @override
  void didUpdateWidget(ThemeRefresher oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.refreshKey == widget.refreshKey) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      void redraw(Element e) {
        e.markNeedsBuild();
        e.visitChildren(redraw);
      }

      context.visitChildElements(redraw);
    });
  }

  @override
  Widget build(BuildContext context) => widget.child;
}
