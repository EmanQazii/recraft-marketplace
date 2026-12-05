import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// "Today", "Yesterday": the 22 px condensed heading over each day of a feed.
class DayHeading extends StatelessWidget {
  const DayHeading(this.label, {super.key});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      header: true,
      child: Text(
        label,
        style: context.type.headline.copyWith(fontSize: 22, color: context.palette.textStrong),
      ),
    );
  }
}
