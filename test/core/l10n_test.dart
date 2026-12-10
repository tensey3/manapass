import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:testflutter/core/l10n/strings_de.dart';
import 'package:testflutter/core/l10n/strings_en.dart';
import 'package:testflutter/core/l10n/strings_es.dart';
import 'package:testflutter/core/l10n/strings_ru.dart';
import 'package:testflutter/features/settings/widgets/language_sheet.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// lib の中で tr('...') に書いた日本語の文を全部集める（'a' 'b' のようにつないだ文も1つにする）。
Set<String> _keysInCode() {
  const lit = r"'(?:[^'\\\n]|\\.)*'";
  final call = RegExp(r"\btr\(\s*((?:" + lit + r"\s*)+)[,)]");
  final keys = <String>{};
  for (final file in Directory('lib').listSync(recursive: true).whereType<File>()) {
    if (!file.path.endsWith('.dart')) continue;
    for (final m in call.allMatches(file.readAsStringSync())) {
      keys.add(RegExp(lit).allMatches(m.group(1)!).map((x) => x.group(0)!.substring(1, x.group(0)!.length - 1)).join());
    }
  }
  return keys;
}

Set<String> _slots(String s) => RegExp(r'\{\w+\}').allMatches(s).map((m) => m.group(0)!).toSet();

void main() {
  final tables = {'en': stringsEn, 'de': stringsDe, 'ru': stringsRu, 'es': stringsEs};

  test('画面の文は、どの言語にも訳がある', () {
    final keys = _keysInCode();
    expect(keys.length, greaterThan(150));
    for (final MapEntry(key: lang, value: table) in tables.entries) {
      final missing = keys.where((k) => !table.containsKey(k)).toList();
      expect(missing, isEmpty, reason: '$lang に訳がない文');
    }
  });

  test('どの言語も、英語と同じ文がそろっている（データから来る名前も）', () {
    for (final MapEntry(key: lang, value: table) in tables.entries) {
      expect(table.keys.toSet(), stringsEn.keys.toSet(), reason: lang);
    }
    expect(languageNames.keys.toSet(), {'ja', ...tables.keys});
  });

  test('訳の {n} などは日本語と同じ', () {
    for (final MapEntry(key: lang, value: table) in tables.entries) {
      table.forEach((ja, text) => expect(_slots(text), _slots(ja), reason: '$lang: $ja'));
    }
  });

  test('tr は言語に合わせて変わり、訳がない文は日本語のまま', () {
    addTearDown(() => appLanguage = 'ja');
    appLanguage = 'ja';
    expect(tr('あと{n}問', {'n': 3}), 'あと3問');
    appLanguage = 'en';
    expect(tr('あと{n}問', {'n': 3}), '3 to go');
    expect(tr('訳のない文'), '訳のない文');
    expect(trData('科目A・ネットワーク'), 'Subject A · ネットワーク');
    expect(trExamTitle('令和7年度 公開問題'), 'FY2025 exam');
    expect(trExamTitle('サンプル問題'), 'Sample questions');
    appLanguage = 'de';
    expect(tr('{n}問', {'n': 5}), '5 Fragen');
    expect(trExamTitle('令和7年度 公開問題'), 'Prüfung 2025');
  });
}
