import 'package:flutter/material.dart';

import '../../theme/theme_context.dart';

/// The 7 px terracotta dot that marks an unread notification or conversation. It pops in
/// and shrinks away when the item is read.
class UnreadDot extends StatelessWidget {
  const UnreadDot({super.key, required this.visible});

  final bool visible;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: visible ? 'Unread' : null,
      child: AnimatedScale(
        scale: visible ? 1 : 0,
        duration: const Duration(milliseconds: 260),
        curve: visible ? Curves.easeOutBack : Curves.easeIn,
        child: Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(color: context.palette.accent, shape: BoxShape.circle),
        ),
      ),
    );
  }
}
