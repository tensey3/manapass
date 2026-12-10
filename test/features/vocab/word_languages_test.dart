import 'dart:convert';
import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:testflutter/features/settings/providers/settings_controller.dart';
import 'package:testflutter/features/vocab/data/vocab_data.dart';
import 'package:testflutter/features/vocab/providers/dictionary_controller.dart';

Map<String, dynamic> _read(String path) => jsonDecode(File(path).readAsStringSync()) as Map<String, dynamic>;

Future<Map<String, Word>> _dictionaryIn(String language) async {
  SharedPreferences.setMockInitialValues({'settings.language': language});
  final container = ProviderContainer();
  addTearDown(container.dispose);
  await container.read(settingsProvider.future);
  return container.read(dictionaryProvider.future);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('各言語の意味のファイル：辞書にある単語だけで、日本語のメモが残っていない', () {
    final words = _read('assets/dict/words.json');
    final japanese = RegExp(r'[぀-ヿ一-鿿]');
    for (final lang in wordLanguages) {
      final table = _read('assets/dict/words_$lang.json');
      expect(table.length, greaterThan(words.length ~/ 2), reason: lang);
      for (final e in table.entries) {
        expect(words.containsKey(e.key), isTrue, reason: '$lang: ${e.key}');
        expect(e.value as String, isNotEmpty);
        expect(japanese.hasMatch(e.value as String), isFalse, reason: '$lang: ${e.key} ${e.value}');
      }
    }
  });

  test('日本語・英語の設定では、今までどおり英語の意味', () async {
    final english = _read('assets/dict/words.json');
    for (final lang in ['ja', 'en']) {
      final dict = await _dictionaryIn(lang);
      final word = dict['管理']!;
      expect(word.meaning, (english['管理'] as Map)['meaning']);
      expect(word.inEnglish, isFalse);
      expect(dict['排他制御']!.inEnglish, isFalse); // 用語集
    }
  });

  test('ドイツ語：ある単語はドイツ語、ない単語と用語集は英語で「英語で表示」の印つき', () async {
    final german = _read('assets/dict/words_de.json');
    final english = _read('assets/dict/words.json');
    final dict = await _dictionaryIn('de');

    expect(dict['管理']!.meaning, german['管理']);
    expect(dict['管理']!.inEnglish, isFalse);

    final missing = english.keys.firstWhere((k) => !german.containsKey(k));
    expect(dict[missing]!.meaning, (english[missing] as Map)['meaning']);
    expect(dict[missing]!.inEnglish, isTrue);

    expect(dict['排他制御']!.meaning, glossary['排他制御']!.meaning);
    expect(dict['排他制御']!.inEnglish, isTrue);
  });
}
