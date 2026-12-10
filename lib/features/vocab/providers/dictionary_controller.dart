import 'dart:convert';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../settings/providers/settings_controller.dart';
import '../data/vocab_data.dart';

/// 英語のほかに、単語の意味がある言語（assets/dict/words_<言語>.json）。
/// tool/questions/add_word_languages.py で JMdict から作る。
const wordLanguages = {'de', 'ru', 'es'};

/// 調べられる全部の単語：チームの用語集（確認済み）+ 問題に出てくる単語の一般の辞書（JMdict）。
/// 同じ言葉が両方にあるときは、用語集の意味を使う。
/// 辞書のファイル（assets/dict/words.json）は tool/questions/add_furigana.py で作る。
/// 設定の言語がドイツ語・ロシア語・スペイン語なら、その言語の意味を使う。
/// その言語の意味がない単語（用語集の単語も）は、英語の意味を出して inEnglish にする。
final dictionaryProvider = FutureProvider<Map<String, Word>>((ref) async {
  final language = ref.watch(settingsProvider.select((s) => s.valueOrNull?.language)) ?? 'ja';
  final ownLanguage = wordLanguages.contains(language);
  var translated = const <String, dynamic>{};
  if (ownLanguage) {
    try {
      translated = jsonDecode(await rootBundle.loadString('assets/dict/words_$language.json')) as Map<String, dynamic>;
    } catch (_) {
      // 読めなければ、全部英語で出す
    }
  }
  final words = <String, Word>{};
  try {
    final raw = jsonDecode(await rootBundle.loadString('assets/dict/words.json')) as Map<String, dynamic>;
    for (final e in raw.entries) {
      final v = e.value as Map<String, dynamic>;
      words[e.key] = Word(
        text: e.key,
        reading: v['reading'] as String?,
        meaning: translated[e.key] as String? ?? v['meaning'] as String? ?? '',
        label: WordLabel.general,
        inEnglish: ownLanguage && !translated.containsKey(e.key),
      );
    }
  } catch (_) {
    // 辞書が読めなくても、用語集だけで使えるようにする
  }
  words.addAll(ownLanguage ? glossary.map((k, w) => MapEntry(k, w.copyWith(inEnglish: true))) : glossary);
  return words;
});
