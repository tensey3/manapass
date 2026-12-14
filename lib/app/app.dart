import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/l10n/tr.dart';
import '../core/theme/app_theme.dart';
import '../core/theme/theme_refresher.dart';
import '../features/auth/providers/auth_controller.dart';
import '../features/settings/data/theme_options.dart';
import '../features/settings/providers/settings_controller.dart';
import 'router/app_router.dart';

class App extends ConsumerWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // 設定画面（見た目）で選んだフォントとテーマカラーを、アプリ全体に使う
    final font = ref.watch(settingsProvider.select((s) => s.valueOrNull?.font));
    final themeId = ref.watch(settingsProvider.select((s) => s.valueOrNull?.themeId)) ?? 'blue';
    AppColors.usePrimary(themePresetOf(themeId).primary);
    // 設定で選んだ言語。変わったら ThemeRefresher が全部の画面を描き直す
    final language = ref.watch(settingsProvider.select((s) => s.valueOrNull?.language)) ?? 'ja';
    appLanguage = language;
    // 設定の「モード」：ライト / ダーク / 端末に合わせる（端末の明るさが変わると、ここが描き直される）
    final mode = ref.watch(settingsProvider.select((s) => s.valueOrNull?.themeMode)) ?? ThemeMode.system;
    // ログインしていない間（ログイン・新規登録の画面）は、いつもライト。
    // メールのログイン画面は router を通らずに開くので、AlwaysLight だけでは足りない
    final loggedIn = ref.watch(authStateProvider.select((s) => s.valueOrNull != null));
    final dark = loggedIn &&
        switch (mode) {
          ThemeMode.dark => true,
          ThemeMode.light => false,
          ThemeMode.system => MediaQuery.platformBrightnessOf(context) == Brightness.dark,
        };
    AppColors.useDark(dark);
    final theme = dark ? AppTheme.dark : AppTheme.light;

    return MaterialApp.router(
      title: 'まなパス',
      debugShowCheckedModeBanner: false,
      theme: font == null ? theme : theme.copyWith(textTheme: fontTextTheme(font, theme.textTheme)),
      routerConfig: appRouter,
      builder: (context, child) =>
          ThemeRefresher(refreshKey: '$themeId/$language/$dark', child: child ?? const SizedBox()),
    );
  }
}

