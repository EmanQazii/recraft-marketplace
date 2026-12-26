import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/constants/app_assets.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/widgets/icons/app_icon.dart';
import '../application/saved_controller.dart';

/// The heart on cards and detail pages. Saving fills it terracotta with a little bounce.
class SaveButton extends ConsumerStatefulWidget {
  const SaveButton({
    super.key,
    required this.type,
    required this.id,
    this.size = 32,
    this.background,
  });

  /// `listing`, `product` or `craftsman`.
  final String type;
  final int id;

  /// 32 on cards, 44 on detail pages.
  final double size;

  /// Fill behind the heart; cream by default, translucent white over photos.
  final Color? background;

  @override
  ConsumerState<SaveButton> createState() => _SaveButtonState();
}

class _SaveButtonState extends ConsumerState<SaveButton> with SingleTickerProviderStateMixin {
  late final AnimationController _pop = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 420),
  );

  @override
  void dispose() {
    _pop.dispose();
    super.dispose();
  }

  Future<void> _toggle() async {
    unawaited(HapticFeedback.lightImpact());
    final messenger = ScaffoldMessenger.of(context);
    final animate = !MediaQuery.disableAnimationsOf(context);
    try {
      final saved = await ref.read(savedProvider.notifier).toggle(widget.type, widget.id);
      if (saved && animate && mounted) await _pop.forward(from: 0);
    } on ApiException catch (error) {
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final saved = ref.watch(
      savedProvider.select((keys) => keys.contains(savedKey(widget.type, widget.id))),
    );
    final iconSize = widget.size * (widget.size > 36 ? 0.55 : 0.62);
    return Semantics(
      button: true,
      toggled: saved,
      label: saved ? 'Remove from saved' : 'Save',
      excludeSemantics: true,
      child: Material(
        color: widget.background ?? palette.field,
        shape: const CircleBorder(),
        child: InkWell(
          customBorder: const CircleBorder(),
          onTap: _toggle,
          child: SizedBox.square(
            dimension: widget.size,
            child: Center(
              child: AnimatedBuilder(
                animation: _pop,
                builder: (context, child) {
                  // 1 → 1.35 → 1 with a slight overshoot.
                  final t = _pop.value;
                  final scale =
                      1 + 0.35 * Curves.easeOut.transform(t < 0.4 ? t / 0.4 : (1 - t) / 0.6);
                  return Transform.scale(scale: scale, child: child);
                },
                child: AnimatedSwitcher(
                  duration: const Duration(milliseconds: 200),
                  child: saved
                      ? Icon(
                          Icons.favorite_rounded,
                          key: const ValueKey(true),
                          size: iconSize + 2,
                          color: palette.accent,
                        )
                      : AppIcon(
                          AppAssets.iconHeart,
                          key: const ValueKey(false),
                          size: iconSize,
                          color: palette.textStrong,
                        ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
