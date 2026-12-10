import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../data/theme_options.dart';
import '../providers/account_controller.dart';
import '../providers/exam_goal_controller.dart';
import '../providers/settings_controller.dart';
import '../settings_routes.dart';
import '../widgets/language_sheet.dart';
import '../widgets/settings_page.dart';
import '../widgets/settings_tile.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 設定：アカウント、学習、表示（見た目と言語）、このアプリについて。
class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final settings = ref.watch(settingsProvider).valueOrNull;
    final goal = ref.watch(examGoalProvider).valueOrNull;
    final account = ref.watch(accountProvider);

    return SettingsPage(
      title: tr('設定'),
      showBack: false,
      children: [
        SettingsGroup(
          children: [
            SettingsRow(
              icon: Icons.person_rounded,
              title: tr('アカウント'),
              value: account?.name ?? tr('ログインしていません'),
              onTap: () => context.push(SettingsRoutes.account),
            ),
          ],
        ),
        const SizedBox(height: 22),
        SettingsGroup(
          title: tr('学習'),
          children: [
            SettingsRow(
              icon: Icons.event_rounded,
              title: tr('試験日と目標'),
              value: goal == null ? null : DateFormat.MMMEd(dateLocale).format(goal.examDate),
              onTap: () => context.push(SettingsRoutes.examGoal),
            ),
            SettingsRow(
              icon: Icons.translate_rounded,
              title: tr('ふりがな・英語サポート'),
              value: settings == null ? null : (settings.furigana ? tr('オン') : tr('オフ')),
              onTap: () => context.push(SettingsRoutes.furigana),
            ),
          ],
        ),
        const SizedBox(height: 22),
        SettingsGroup(
          title: tr('表示'),
          children: [
            SettingsRow(
              icon: Icons.palette_rounded,
              title: tr('見た目'),
              value: settings == null ? null : tr(themePresetOf(settings.themeId).name),
              onTap: () => context.push(SettingsRoutes.appearance),
            ),
            SettingsRow(
              icon: Icons.language_rounded,
              title: tr('言語'),
              value: settings == null ? null : languageNames[settings.language],
              onTap: () => showLanguageSheet(context, ref),
            ),
          ],
        ),
        const SizedBox(height: 22),
        SettingsGroup(
          title: tr('このアプリについて'),
          children: [
            SettingsRow(
              icon: Icons.description_outlined,
              title: tr('利用規約'),
              color: SettingsStyle.muted,
              onTap: () => context.push(SettingsRoutes.terms),
            ),
            SettingsRow(
              icon: Icons.privacy_tip_outlined,
              title: tr('プライバシーポリシー'),
              color: SettingsStyle.muted,
              onTap: () => context.push(SettingsRoutes.privacy),
            ),
            SettingsRow(
              icon: Icons.source_outlined,
              title: tr('出典・ライセンス'),
              subtitle: tr('IPA 過去問題・辞書データなど'),
              color: SettingsStyle.muted,
              onTap: () => context.push(SettingsRoutes.licenses),
            ),
            SettingsRow(
              icon: Icons.info_outline_rounded,
              title: tr('バージョン'),
              value: appVersion,
              color: SettingsStyle.muted,
            ),
          ],
        ),
      ],
    );
  }
}

const appVersion = '1.0.0';
