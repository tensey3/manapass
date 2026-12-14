import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers/settings_controller.dart';
import 'settings_page.dart';
import 'package:testflutter/core/l10n/tr.dart';
import 'package:testflutter/core/theme/app_theme.dart';

/// 言語の名前は、それぞれの言語で書く。
const languageNames = {'ja': '日本語', 'en': 'English', 'de': 'Deutsch', 'ru': 'Русский', 'es': 'Español'};

/// 下から出る言語の選択シート。
/// 横長の画面（PC のブラウザなど）では下のシートが低くなるので、入りきらなければスクロールする。
void showLanguageSheet(BuildContext context, WidgetRef ref) {
  showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    isScrollControlled: true,
    backgroundColor: AppColors.surface,
    constraints: const BoxConstraints(maxWidth: 560),
    builder: (sheetContext) => Consumer(
      builder: (context, ref, _) {
        final current = ref.watch(settingsProvider).valueOrNull?.language;
        return SafeArea(
          top: false,
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: EdgeInsets.fromLTRB(8, 0, 8, 10),
                  child: Text(tr('言語'), style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900)),
                ),
                for (final MapEntry(key: code, value: name) in languageNames.entries)
                  ListTile(
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(SettingsStyle.smallRadius)),
                    title: Text(name, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                    trailing: current == code
                        ? Icon(Icons.check_circle_rounded, color: SettingsStyle.primary)
                        : null,
                    onTap: () {
                      ref.read(settingsProvider.notifier).setLanguage(code);
                      Navigator.pop(sheetContext);
                    },
                  ),
                const SizedBox(height: 8),
                NoteBox(tr('問題文は日本語のままです。メニューやボタンの言葉が変わります。')),
              ],
            ),
          ),
        );
      },
    ),
  );
}
