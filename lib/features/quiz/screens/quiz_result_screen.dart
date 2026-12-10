import 'package:flutter/material.dart';

import '../../../core/theme/app_theme.dart';
import '../../../data/models/question.dart';
import 'question_answer_screen.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 解き終わったときの結果：正解数、1問ずつの ○×、間違えた問題の解き直し。
class QuizResultScreen extends StatelessWidget {
  const QuizResultScreen({
    super.key,
    required this.title,
    required this.questions,
    required this.correct,
    this.passLine,
  });

  final String title;
  final List<Question> questions;
  final List<bool> correct; // questions と同じ順
  final double? passLine; // 模擬試験の合格の目安（0.6 など）。null なら出さない

  @override
  Widget build(BuildContext context) {
    final total = questions.length;
    final score = correct.where((c) => c).length;
    final rate = total == 0 ? 0.0 : score / total;
    final wrong = [
      for (var i = 0; i < total; i++)
        if (!correct[i]) questions[i],
    ];
    final passed = passLine == null ? null : rate >= passLine!;

    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
        leading: IconButton(
          icon: const Icon(Icons.close_rounded),
          tooltip: tr('閉じる'),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text(tr('結果'), textAlign: TextAlign.center, style: TextStyle(fontSize: 16, color: AppColors.textMuted)),
              const SizedBox(height: 6),
              Text(tr('{score} / {total} 問 正解', {'score': score, 'total': total}),
                  textAlign: TextAlign.center, style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800)),
              Text(tr('正答率 {p}%', {'p': (rate * 100).round()}),
                  textAlign: TextAlign.center, style: const TextStyle(fontSize: 15, color: AppColors.textMuted)),
              if (passed != null) ...[
                const SizedBox(height: 10),
                Text(
                  passed ? tr('合格ライン（{p}%）に届きました', {'p': (passLine! * 100).round()}) : tr('合格ライン（{p}%）まであと少し', {'p': (passLine! * 100).round()}),
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w800,
                    color: passed ? AppColors.success : const Color(0xFFE5484D),
                  ),
                ),
              ],
              const SizedBox(height: 20),
              for (var i = 0; i < total; i++)
                Container(
                  margin: const EdgeInsets.only(bottom: 8),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppColors.track),
                  ),
                  child: Row(
                    children: [
                      Icon(
                        correct[i] ? Icons.circle_outlined : Icons.close_rounded,
                        color: correct[i] ? AppColors.success : const Color(0xFFE5484D),
                      ),
                      const SizedBox(width: 12),
                      if (questions[i].number != null)
                        Padding(
                          padding: const EdgeInsets.only(right: 10),
                          child: Text(tr('問{n}', {'n': questions[i].number}), style: const TextStyle(fontWeight: FontWeight.w800)),
                        ),
                      Expanded(
                        child: Text(
                          questions[i].questionText.replaceAll('\n', ' '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: AppColors.textMuted),
                        ),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 16),
              if (wrong.isNotEmpty)
                FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.primary,
                    minimumSize: const Size.fromHeight(50),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  ),
                  onPressed: () => Navigator.of(context).pushReplacement(
                    MaterialPageRoute<void>(
                      builder: (_) => QuestionAnswerScreen(title: tr('{title}（解き直し）', {'title': title}), questions: wrong),
                    ),
                  ),
                  child: Text(tr('間違えた{n}問を解き直す', {'n': wrong.length}), style: const TextStyle(fontWeight: FontWeight.w800)),
                ),
              const SizedBox(height: 10),
              OutlinedButton(
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.fromHeight(50),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                ),
                onPressed: () => Navigator.of(context).pop(),
                child: Text(tr('閉じる'), style: TextStyle(fontWeight: FontWeight.w800)),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
