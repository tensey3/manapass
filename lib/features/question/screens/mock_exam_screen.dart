import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../data/repositories/question_repository.dart';
import '../../quiz/screens/mock_exam_screen.dart';
import '../../quiz/screens/question_answer_screen.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 模擬試験の設定（科目を選んで開始）。
/// 本番の時間配分に合わせる：科目A は 60問90分（1問1.5分）、科目B は 20問100分（1問5分）。
class MockExamScreen extends ConsumerStatefulWidget {
  const MockExamScreen({super.key});

  @override
  ConsumerState<MockExamScreen> createState() => _MockExamScreenState();
}

class _MockExamScreenState extends ConsumerState<MockExamScreen> {
  // 選択状態を管理する変数 (0: 科目A, 1: 科目B)
  int _selectedSubjectIndex = 0;
  bool _starting = false;

  static const _countA = 20;
  static const _countB = 6;
  static const _minutesA = 30; // 20問 × 1.5分
  static const _minutesB = 30; // 6問 × 5分

  Future<void> _start(bool isSubjectA) async {
    setState(() => _starting = true);
    try {
      final subject = isSubjectA ? '科目A' : '科目B';
      final all = await ref.read(questionRepositoryProvider).getAllQuestions();
      // 古い午後の問題（空欄ごとに分けたもの）は模擬試験に入れない
      final pool = all.where((q) => q.subject == subject && q.sameAs == null && !q.isSplitBlank).toList()
        ..shuffle(Random());
      final questions = pool.take(isSubjectA ? _countA : _countB).toList();
      if (!mounted || questions.isEmpty) return;
      await Navigator.of(context, rootNavigator: true).push(
        MaterialPageRoute<void>(
          builder: (_) => MockExamSessionScreen(
            title: tr('模擬試験 {subject}', {'subject': trData(subject)}),
            questions: questions,
            timeLimit: Duration(minutes: isSubjectA ? _minutesA : _minutesB),
          ),
        ),
      );
      refreshAnswerCounts(ref);
    } finally {
      if (mounted) setState(() => _starting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isSubjectA = _selectedSubjectIndex == 0;

    return Scaffold(
      backgroundColor: AppColors.backgroundSoft,
      appBar: AppBar(
        title: Text(tr('模擬試験')),
        backgroundColor: AppColors.background,
        foregroundColor: AppColors.black87,
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // ① 科目切り替えタブ
            Container(
              width: double.infinity,
              height: 40,
              decoration: BoxDecoration(
                color: AppColors.grey200,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: GestureDetector(
                      onTap: () => setState(() => _selectedSubjectIndex = 0),
                      child: Container(
                        alignment: Alignment.center,
                        margin: const EdgeInsets.all(3),
                        decoration: BoxDecoration(
                          color: isSubjectA ? AppColors.surface : Colors.transparent,
                          borderRadius: BorderRadius.circular(6),
                          boxShadow: isSubjectA
                              ? [const BoxShadow(color: Colors.black12, blurRadius: 4, offset: Offset(0, 2))]
                              : [],
                        ),
                        child: Text(
                          tr('科目A'),
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w500,
                            color: isSubjectA ? AppColors.primary : AppColors.grey600,
                          ),
                        ),
                      ),
                    ),
                  ),
                  Expanded(
                    child: GestureDetector(
                      onTap: () => setState(() => _selectedSubjectIndex = 1),
                      child: Container(
                        alignment: Alignment.center,
                        margin: const EdgeInsets.all(3),
                        decoration: BoxDecoration(
                          color: !isSubjectA ? AppColors.surface : Colors.transparent,
                          borderRadius: BorderRadius.circular(6),
                          boxShadow: !isSubjectA
                              ? [const BoxShadow(color: Colors.black12, blurRadius: 4, offset: Offset(0, 2))]
                              : [],
                        ),
                        child: Text(
                          tr('科目B'),
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w500,
                            color: !isSubjectA ? AppColors.primary : AppColors.grey600,
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // ② 試験情報カード群
            Container(
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.grey200),
              ),
              child: Column(
                children: [
                  // 問題数
                  _buildInfoTile(
                    icon: Icons.list_alt,
                    title: tr('問題数'),
                    subtitle: isSubjectA ? tr('本番は60問・90分') : tr('本番は20問・100分'),
                    trailing: tr('{n}問', {'n': isSubjectA ? _countA : _countB}),
                  ),
                  const Divider(height: 1, indent: 16, endIndent: 16),
                  // 制限時間
                  _buildInfoTile(
                    icon: Icons.timer_outlined,
                    title: tr('制限時間'),
                    subtitle: '',
                    trailing: tr('{m}分', {'m': isSubjectA ? _minutesA : _minutesB}),
                  ),
                  const Divider(height: 1, indent: 16, endIndent: 16),
                  // 合格の目安
                  _buildInfoTile(
                    icon: Icons.flag_outlined,
                    title: tr('合格の目安'),
                    subtitle: '',
                    trailing: '60%',
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            const SizedBox(height: 8),

            // 注意事項のテキスト
            Center(
              child: Text(
                tr('答えは最後にまとめて表示されます'),
                style: TextStyle(color: AppColors.grey600, fontSize: 12),
              ),
            ),
            const SizedBox(height: 32),

            // ③ 開始するボタン
            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.primary,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
                  ),
                  elevation: 0,
                ),
                onPressed: _starting ? null : () => _start(isSubjectA),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(Icons.play_arrow, size: 20),
                    SizedBox(width: 4),
                    Text(
                      tr('開始する'),
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // 情報カード内の各行を作るヘルパーウィジェット
  Widget _buildInfoTile({
    required IconData icon,
    required String title,
    required String subtitle,
    required String trailing,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      child: Row(
        children: [
          Icon(icon, color: AppColors.primary, size: 22),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.bold,
                    color: AppColors.black87,
                  ),
                ),
                if (subtitle.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    style: TextStyle(
                      fontSize: 12,
                      color: AppColors.grey600,
                    ),
                  ),
                ],
              ],
            ),
          ),
          Text(
            trailing,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,
              color: AppColors.black87,
            ),
          ),
        ],
      ),
    );
  }
}