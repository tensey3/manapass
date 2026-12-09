import 'package:flutter/material.dart';

/// 色はそれぞれの画面が AppColors から読むので、テーマカラーが変わったら
/// 開いている画面をすべて描き直して新しい色にする（入力中の内容や画面の位置はそのまま）。
class ThemeRefresher extends StatefulWidget {
  const ThemeRefresher({super.key, required this.themeId, required this.child});

  final String themeId;
  final Widget child;

  @override
  State<ThemeRefresher> createState() => ThemeRefresherState();
}

class ThemeRefresherState extends State<ThemeRefresher> {
  @override
  void didUpdateWidget(ThemeRefresher oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.themeId == widget.themeId) return;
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
