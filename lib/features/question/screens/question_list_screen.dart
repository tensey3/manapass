import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/routes.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/repositories/question_repository.dart';
import '../../quiz/screens/question_answer_screen.dart';
import '../providers/question_list_controller.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 問題画面：ランダムクイズ・模擬試験 と、年度別の問題（科目A / 科目B）。
class QuestionListScreen extends ConsumerWidget {
  const QuestionListScreen({super.key});

  static const _subjects = ['科目A', '科目B'];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final subject = ref.watch(selectedSubjectProvider);
    final exams = ref.watch(examsProvider);
    // 解答の記録が読めなくても（未ログイン・通信エラー）一覧は出す
    final records = ref.watch(answerRecordsProvider).valueOrNull ?? const <String, AnswerRecord>{};

    return Scaffold(
      backgroundColor: AppColors.backgroundSoft,
      body: RefreshIndicator(
        onRefresh: () => ref.refresh(answerRecordsProvider.future),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            Text(tr('問題'), style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: AppColors.black87)),
            const SizedBox(height: 20),
            Row(
              children: [
                _ActionButton(icon: Icons.shuffle_rounded, label: tr('ランダムクイズ'), onTap: () => context.push(Routes.randomQuiz)),
                const SizedBox(width: 16),
                _ActionButton(icon: Icons.timer, label: tr('模擬試験'), onTap: () => context.push(Routes.mockExam)),
              ],
            ),
            const SizedBox(height: 24),
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              runSpacing: 12,
              spacing: 12,
              children: [
                Text(tr('年度別'), style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: AppColors.black87)),
                _SubjectTabs(
                  subjects: _subjects,
                  selected: subject,
                  onChanged: (s) => ref.read(selectedSubjectProvider.notifier).state = s,
                ),
              ],
            ),
            const SizedBox(height: 16),
            exams.when(
              loading: () => const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (error, _) => Column(
                children: [
                  Text(tr('問題を読み込めませんでした')),
                  TextButton(onPressed: () => ref.invalidate(examsProvider), child: Text(tr('再読み込み'))),
                ],
              ),
              data: (all) => Column(
                children: [
                  for (final exam in all.where((e) => e.subject == subject))
                    _ExamCard(
                      exam: exam,
                      solved: solvedCount(exam.id, records),
                      onTap: () => _open(context, ref, exam, records),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// まだ解いていない最初の問題から始める（全部解いていたら1問目から）。
  Future<void> _open(BuildContext context, WidgetRef ref, ExamInfo exam, Map<String, AnswerRecord> records) async {
    final questions = await ref.read(examQuestionsProvider(exam.id).future);
    if (!context.mounted || questions.isEmpty) return;
    var start = questions.indexWhere((q) => !records.containsKey(q.id.toString()));
    if (start < 0) start = 0;
    await openQuiz(context, ref, title: '${trExamTitle(exam.title)} ${trData(exam.subject)}', questions: questions, startIndex: start);
  }
}

class _ActionButton extends StatelessWidget {
  const _ActionButton({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 4),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppColors.grey200),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, color: AppColors.primary, size: 24),
              const SizedBox(height: 8),
              Text(label,
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500, color: AppColors.black87)),
            ],
          ),
        ),
      ),
    );
  }
}

/// 科目A / 科目B の切り替え
class _SubjectTabs extends StatelessWidget {
  const _SubjectTabs({required this.subjects, required this.selected, required this.onChanged});

  final List<String> subjects;
  final String selected;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 290,
      height: 40,
      decoration: BoxDecoration(color: AppColors.grey200, borderRadius: BorderRadius.circular(8)),
      child: Row(
        children: [
          for (final s in subjects)
            Expanded(
              child: GestureDetector(
                onTap: () => onChanged(s),
                child: Container(
                  alignment: Alignment.center,
                  margin: const EdgeInsets.all(3),
                  decoration: BoxDecoration(
                    color: s == selected ? AppColors.surface : Colors.transparent,
                    borderRadius: BorderRadius.circular(6),
                    boxShadow: s == selected
                        ? [BoxShadow(color: Colors.black.withValues(alpha: 0.05), blurRadius: 4, offset: const Offset(0, 2))]
                        : const [],
                  ),
                  child: Text(
                    trData(s),
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w500,
                      color: s == selected ? AppColors.primary : AppColors.grey600,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// 1回分の試験のカード：名前・問題数・解いた数
class _ExamCard extends StatelessWidget {
  const _ExamCard({required this.exam, required this.solved, required this.onTap});

  final ExamInfo exam;
  final int solved;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final total = exam.count;
    final done = total > 0 && solved >= total;
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.grey200),
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: AppColors.menuSelectedBg, borderRadius: BorderRadius.circular(8)),
                  child: Icon(Icons.folder, color: AppColors.primary, size: 20),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(trExamTitle(exam.title),
                          style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: AppColors.black87)),
                      const SizedBox(height: 4),
                      Text(tr('{subject}・{n}問', {'subject': trData(exam.subject), 'n': total}), style: TextStyle(fontSize: 12, color: Colors.grey[600])),
                    ],
                  ),
                ),
                SizedBox(
                  width: 80,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text('$solved/$total',
                          style: TextStyle(fontSize: 12, fontWeight: FontWeight.w500, color: AppColors.black54)),
                      const SizedBox(height: 4),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(4),
                        child: LinearProgressIndicator(
                          value: total > 0 ? (solved / total).clamp(0.0, 1.0) : 0,
                          backgroundColor: AppColors.grey200,
                          color: done ? AppColors.success : AppColors.primary,
                          minHeight: 6,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 16),
                const Icon(Icons.chevron_right, color: Colors.grey),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
