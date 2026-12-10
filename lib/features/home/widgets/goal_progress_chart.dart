import 'dart:math';

import 'package:flutter/material.dart';

import '../../../core/theme/app_theme.dart';
import '../providers/home_data_source.dart';
import 'home_card.dart';
import 'package:testflutter/core/l10n/tr.dart';

/// 今日の目標の進み具合を丸いグラフで表示するカード。
class GoalProgressChart extends StatelessWidget {
  const GoalProgressChart({super.key, required this.data, this.width = 220, this.height});

  final HomeData data;
  final double width;
  final double? height;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    return HomeCard(
      width: width,
      height: height,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          SizedBox(
            width: 104,
            height: 104,
            child: CustomPaint(
              painter: _RingPainter(
                progress: data.progress,
                trackColor: AppColors.track,
                color: AppColors.success,
                strokeWidth: 12,
              ),
              child: Center(
                child: Text.rich(
                  TextSpan(
                    text: '${data.todayAnswered}',
                    style: textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                    children: [
                      TextSpan(
                        text: '/${data.totalQuestions > 0 ? data.totalQuestions : data.dailyGoal}',
                        style: textTheme.labelMedium?.copyWith(
                          color: AppColors.textMuted,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            tr('今日の目標'),
            style: textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
          ),
          Text(
            data.remaining == 0 ? tr('目標達成!') : tr('あと{n}問', {'n': data.remaining}),
            style: textTheme.labelMedium?.copyWith(
              color: AppColors.textMuted,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    );
  }
}

class _RingPainter extends CustomPainter {
  const _RingPainter({
    required this.progress,
    required this.trackColor,
    required this.color,
    required this.strokeWidth,
  });

  final double progress;
  final Color trackColor;
  final Color color;
  final double strokeWidth;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = (Offset.zero & size).deflate(strokeWidth / 2);
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round
      ..color = trackColor;
    canvas.drawArc(rect, 0, 2 * pi, false, paint);
    if (progress > 0) {
      paint.color = color;
      canvas.drawArc(rect, -pi / 2, 2 * pi * progress, false, paint);
    }
  }

  @override
  bool shouldRepaint(_RingPainter oldDelegate) =>
      oldDelegate.progress != progress ||
      oldDelegate.trackColor != trackColor ||
      oldDelegate.color != color ||
      oldDelegate.strokeWidth != strokeWidth;
}
