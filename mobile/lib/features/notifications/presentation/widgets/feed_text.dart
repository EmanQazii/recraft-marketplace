import 'package:flutter/material.dart';

import '../../../../core/theme/theme_context.dart';

/// The text styles shared by feed rows: a bold 16 px title, a 13 px muted body and a
/// 12 px time, all at Figma's 1.23 line height.
class FeedText {
  FeedText.of(BuildContext context)
    : title = context.type.label.copyWith(
        fontSize: 16,
        fontWeight: FontWeight.w700,
        height: 1.23,
        color: context.palette.textStrong,
      ),
      body = context.type.label.copyWith(
        fontSize: 13,
        fontWeight: FontWeight.w400,
        height: 1.23,
        color: context.palette.textSubtle,
      ),
      time = context.type.label.copyWith(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        height: 1.23,
        color: context.palette.textSubtle,
      ),
      kind = context.type.label.copyWith(
        fontSize: 12,
        fontWeight: FontWeight.w700,
        height: 1.23,
        color: context.palette.primary,
      );

  final TextStyle title;
  final TextStyle body;
  final TextStyle time;

  /// The small olive line over a title ("Quote received", "Seller · Fir Wood Offcuts").
  final TextStyle kind;
}
