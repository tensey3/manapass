import 'strings_de.dart';
import 'strings_en.dart';
import 'strings_es.dart';
import 'strings_ru.dart';

/// アプリの表示言語（設定の「言語」）。app.dart が設定に合わせて変える。
/// 言語が変わると ThemeRefresher が開いている画面をすべて描き直す。
String appLanguage = 'ja';

/// 言語ごとの訳。キーは日本語の文。ない言語・ない文は日本語のまま出す。
const _tables = <String, Map<String, String>>{
  'en': stringsEn,
  'de': stringsDe,
  'ru': stringsRu,
  'es': stringsEs,
};

/// 画面に出す文を、今の言語にする。
/// 数などを入れるときは、文に {名前} を書いて args で渡す：
///   tr('あと{n}問', {'n': 3}) → 「あと3問」 / 「3 left」
String tr(String ja, [Map<String, Object?> args = const {}]) {
  var text = _tables[appLanguage]?[ja] ?? ja;
  args.forEach((key, value) => text = text.replaceAll('{$key}', '$value'));
  return text;
}

/// データから来た名前（科目A・その他 など）を訳す。「・」でつないだものは一つずつ訳す。
/// 訳がないもの（分野名など）は、そのまま出す。
String trData(String ja) => ja.split('・').map(tr).join(appLanguage == 'ja' ? '・' : ' · ');

/// 問題の回の名前（令和7年度 公開問題・サンプル問題）を訳す。令和N年度 = 西暦 2018+N 年度。
String trExamTitle(String title) {
  if (appLanguage == 'ja') return title;
  final m = RegExp(r'^令和(\d+)年度 公開問題$').firstMatch(title);
  if (m != null) return tr('{y}年度 公開問題', {'y': 2018 + int.parse(m.group(1)!)});
  return tr(title);
}

/// intl の DateFormat に渡す言語。
String get dateLocale => appLanguage;
