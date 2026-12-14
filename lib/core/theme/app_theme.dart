import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// アプリの色。ライトとダークの2通りがあり、設定（見た目）の「モード」で変わる。
/// 画面はここから色を読む。app.dart が usePrimary・useDark で今の色を入れ、
/// 変わったら ThemeRefresher が開いている画面をすべて描き直す。
abstract final class AppColors {
  // メインの色は、設定（見た目）で選んだテーマカラーに変わる。
  static Color _primary = const Color(0xFF3B9BFF);
  static bool _dark = false;

  static Color get primary => _primary;
  static bool get isDark => _dark;

  static void usePrimary(Color color) => _primary = color;
  static void useDark(bool dark) => _dark = dark;

  /// ライトの色とダークの色から、今のモードの色（画面ごとの色の表でも使う）
  static Color pick(int light, int dark) => Color(_dark ? dark : light);

  // ---- 地と面
  static Color get background => pick(0xFFFFFFFF, 0xFF0F1723); // 画面の地
  static Color get backgroundSoft => pick(0xFFFAFAFA, 0xFF0F1723); // 少し灰色の画面の地
  static Color get surface => pick(0xFFFFFFFF, 0xFF182537); // カード・ダイアログ・下から出るシート
  static Color get surfaceSoft => pick(0xFFF2F5F9, 0xFF1F2E44); // 薄い箱・入力欄・切り替えの地
  static Color get line => pick(0xFFE4E8EE, 0xFF2B3B52); // 枠線・区切り線
  static Color get track => pick(0xFFE3E6EE, 0xFF2B3B52); // 進み具合の棒の地・選択肢の枠
  static Color get cardShadow => pick(0x14000000, 0x33000000);

  // ---- 文字
  static Color get textStrong => pick(0xFF1F2A44, 0xFFEDF2F8);
  static Color get textBody => pick(0xFF374151, 0xFFD5DDE8);
  static Color get textMuted => pick(0xFF8A93A6, 0xFF93A0B4);

  // ---- 問題の一覧・ランダム・模擬試験の画面で使っている灰色と黒（ライトは Flutter の Colors.grey / black と同じ）
  static Color get black87 => pick(0xDD000000, 0xFFEDF2F8);
  static Color get black54 => pick(0x8A000000, 0xFFAAB4C3);
  static Color get grey600 => pick(0xFF757575, 0xFF93A0B4);
  static Color get grey300 => pick(0xFFE0E0E0, 0xFF34465F);
  static Color get grey200 => pick(0xFFEEEEEE, 0xFF2B3B52);
  static Color get selectedBlueBg => pick(0xFFE3F2FD, 0xFF1C3350); // Colors.blue.shade50

  // ---- メインの色を使ったもの
  static Color get primaryGlow => _primary.withValues(alpha: _dark ? 0.25 : 0.35);
  static Color get menuSelectedBg => Color.alphaBlend(_primary.withValues(alpha: _dark ? 0.22 : 0.11), surface);
  static Color get menuSelectedBorder => Color.alphaBlend(_primary.withValues(alpha: 0.45), surface);
  // 薄い背景の上でも読めるように、メインの色をライトでは暗く、ダークでは明るくした文字色
  static Color get menuSelectedText {
    final hsl = HSLColor.fromColor(_primary);
    final lightness = _dark ? (hsl.lightness + (1 - hsl.lightness) * 0.45) : hsl.lightness * 0.7;
    return hsl.withLightness(lightness.clamp(0.0, 1.0)).toColor();
  }

  // ---- 正解・不正解・注意・お知らせ
  static const success = Color(0xFF3CBE4B);
  static const wrong = Color(0xFFE5484D);
  static Color get successBg => pick(0xFFEAF8EC, 0xFF183A27);
  static Color get wrongBg => pick(0xFFFDECEC, 0xFF41222A);
  static Color get successText => pick(0xFF1F8A3A, 0xFF6BD585);
  static Color get wrongText => pick(0xFFC62828, 0xFFFF8A80);
  static const warning = Color(0xFFF08C00);
  static Color get warningText => pick(0xFFB35C00, 0xFFF5A524);
  static Color get infoBg => pick(0xFFE3F1FF, 0xFF1C3350); // 分野などの小さな札
  static Color get infoText => pick(0xFF1E78D6, 0xFF8CC4FF);
}

abstract final class AppTheme {
  static ThemeData get light => _build(dark: false);
  static ThemeData get dark => _build(dark: true);

  // AppColors の今のモードに関係なく、それぞれの色で作る（ログイン画面はいつもライト）
  static ThemeData _build({required bool dark}) {
    Color pick(int light, int darkColor) => Color(dark ? darkColor : light);
    final background = pick(0xFFFFFFFF, 0xFF0F1723);
    final surface = pick(0xFFFFFFFF, 0xFF182537);
    final ink = pick(0xFF1F2A44, 0xFFEDF2F8);
    final line = pick(0xFFE4E8EE, 0xFF2B3B52);
    final scheme = ColorScheme.fromSeed(
      seedColor: AppColors.primary,
      primary: AppColors.primary,
      brightness: dark ? Brightness.dark : Brightness.light,
    );
    // ライトは今までのまま。ダークだけ、面・線・ダイアログ・シート・上のバーの色を決める
    final base = dark
        ? ThemeData(
            useMaterial3: true,
            brightness: Brightness.dark,
            colorScheme: scheme.copyWith(surface: surface, onSurface: ink),
            scaffoldBackgroundColor: background,
            canvasColor: surface,
            cardColor: surface,
            dividerColor: line,
            dialogTheme: DialogThemeData(backgroundColor: surface),
            bottomSheetTheme: BottomSheetThemeData(backgroundColor: surface, modalBackgroundColor: surface),
            appBarTheme: AppBarTheme(backgroundColor: background, foregroundColor: ink, surfaceTintColor: Colors.transparent),
          )
        : ThemeData(useMaterial3: true, colorScheme: scheme, scaffoldBackgroundColor: background);
    return base.copyWith(
      textTheme: GoogleFonts.zenMaruGothicTextTheme(base.textTheme).apply(
        bodyColor: ink,
        displayColor: ink,
      ),
    );
  }
}
