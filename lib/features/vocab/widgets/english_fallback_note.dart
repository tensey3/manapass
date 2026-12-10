import 'package:flutter/material.dart';

import 'package:testflutter/core/l10n/tr.dart';

import '../data/vocab_data.dart';
import 'vocab_page.dart';

/// 選んだ言語の意味が辞書にないとき、意味の下に「英語で表示しています」と出す。
class EnglishFallbackNote extends StatelessWidget {
  const EnglishFallbackNote({super.key, required this.word, this.center = false});

  final Word word;
  final bool center;

  @override
  Widget build(BuildContext context) {
    if (!word.inEnglish) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 6),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        mainAxisAlignment: center ? MainAxisAlignment.center : MainAxisAlignment.start,
        children: [
          Icon(Icons.translate_rounded, size: 15, color: VocabStyle.muted),
          const SizedBox(width: 5),
          Flexible(
            child: Text(
              tr('この言語の意味がないので、英語で表示しています'),
              style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: VocabStyle.muted),
            ),
          ),
        ],
      ),
    );
  }
}
