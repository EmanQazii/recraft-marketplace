import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../plan_strings.dart';

/// Figma "Reference images (optional)": photos picked from the gallery, shown as removable
/// thumbnails with an add tile. The request uploads them once it exists.
class ReferencePhotos extends StatelessWidget {
  const ReferencePhotos({super.key, required this.paths, required this.onChanged});

  static const max = 5;

  final List<String> paths;
  final ValueChanged<List<String>> onChanged;

  Future<void> _add() async {
    final picked = await ImagePicker().pickMultiImage(
      limit: max - paths.length,
      maxWidth: 2000,
      imageQuality: 85,
    );
    if (picked.isEmpty) return;
    onChanged([...paths, ...picked.map((f) => f.path)].take(max).toList());
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    const size = 76.0;
    return Wrap(
      spacing: 10,
      runSpacing: 10,
      children: [
        for (final path in paths)
          Entrance.pop(
            key: ValueKey(path),
            child: SizedBox.square(
              dimension: size,
              child: Stack(
                clipBehavior: Clip.none,
                children: [
                  Positioned.fill(
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: Image.file(File(path), fit: BoxFit.cover),
                    ),
                  ),
                  Positioned(
                    top: -6,
                    right: -6,
                    child: Semantics(
                      button: true,
                      label: 'Remove photo',
                      child: GestureDetector(
                        onTap: () => onChanged([...paths]..remove(path)),
                        child: CircleAvatar(
                          radius: 11,
                          backgroundColor: palette.textStrong,
                          child: Icon(Icons.close_rounded, size: 14, color: palette.field),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        if (paths.length < max)
          Semantics(
            button: true,
            label: PlanStrings.addPhoto,
            child: PressScale(
              child: GestureDetector(
                onTap: _add,
                child: Container(
                  width: paths.isEmpty ? double.infinity : size,
                  height: paths.isEmpty ? 52 : size,
                  decoration: BoxDecoration(
                    color: palette.tonal,
                    borderRadius: BorderRadius.circular(paths.isEmpty ? AppRadii.field : 12),
                  ),
                  padding: const EdgeInsets.symmetric(horizontal: 13),
                  child: Row(
                    mainAxisAlignment: paths.isEmpty
                        ? MainAxisAlignment.start
                        : MainAxisAlignment.center,
                    children: [
                      Icon(Icons.photo_camera_outlined, color: palette.textStrong),
                      if (paths.isEmpty) ...[
                        const SizedBox(width: 8),
                        Text(
                          PlanStrings.addPhoto,
                          style: context.type.label.copyWith(
                            fontWeight: FontWeight.w700,
                            color: palette.primary,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}
