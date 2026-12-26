import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../motion/motion.dart';
import '../../theme/theme_context.dart';
import 'net_image.dart';

/// A photo in a form: one already uploaded, or one picked on this device and not sent yet.
@immutable
sealed class FormPhoto {
  const FormPhoto();

  /// Stable key for list animations.
  String get key;
}

final class UploadedPhoto extends FormPhoto {
  const UploadedPhoto({required this.id, required this.url});

  final int id;
  final String url;

  @override
  String get key => 'id:$id';
}

final class PickedPhoto extends FormPhoto {
  const PickedPhoto(this.path);

  final String path;

  @override
  String get key => 'file:$path';
}

/// Figma "Photo uploader and previews": the photos as removable tiles, the first marked as
/// the cover, then an "Add photos" tile that opens the gallery.
class PhotoPicker extends StatelessWidget {
  const PhotoPicker({
    super.key,
    required this.photos,
    required this.onChanged,
    required this.addLabel,
    required this.coverLabel,
    this.max = 6,
    this.errorText,
  });

  final List<FormPhoto> photos;
  final ValueChanged<List<FormPhoto>> onChanged;
  final String addLabel;
  final String coverLabel;
  final int max;
  final String? errorText;

  static const _tile = Size(94, 81);

  Future<void> _add() async {
    final picked = await ImagePicker().pickMultiImage(
      limit: max - photos.length,
      maxWidth: 2000,
      imageQuality: 85,
    );
    if (picked.isEmpty) return;
    onChanged([...photos, ...picked.map((f) => PickedPhoto(f.path))].take(max).toList());
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final type = context.type;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final (i, photo) in photos.indexed)
              Entrance.pop(
                key: ValueKey(photo.key),
                child: _Tile(
                  size: _tile,
                  photo: photo,
                  cover: i == 0 ? coverLabel : null,
                  onRemove: () => onChanged([...photos]..removeAt(i)),
                ),
              ),
            if (photos.length < max)
              Semantics(
                button: true,
                label: addLabel,
                child: PressScale(
                  child: GestureDetector(
                    onTap: _add,
                    child: Container(
                      width: _tile.width,
                      height: _tile.height,
                      decoration: BoxDecoration(
                        color: palette.tonal,
                        borderRadius: BorderRadius.circular(12),
                        border: errorText != null
                            ? Border.all(color: palette.danger, width: 1.5)
                            : null,
                      ),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.photo_camera_outlined, size: 20, color: palette.primaryDeep),
                          const SizedBox(height: 4),
                          Text(
                            addLabel,
                            style: type.micro.copyWith(
                              fontWeight: FontWeight.w700,
                              color: palette.primary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
        if (errorText != null)
          Padding(
            padding: const EdgeInsets.only(top: 6, left: 4),
            child: Text(errorText!, style: type.micro.copyWith(color: palette.danger)),
          ),
      ],
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile({required this.size, required this.photo, required this.onRemove, this.cover});

  final Size size;
  final FormPhoto photo;
  final VoidCallback onRemove;
  final String? cover;

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    return SizedBox.fromSize(
      size: size,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: switch (photo) {
              UploadedPhoto(:final url) => NetImage(url: url, radius: 12),
              PickedPhoto(:final path) => ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Image.file(
                  File(path),
                  fit: BoxFit.cover,
                  errorBuilder: (context, _, _) => ColoredBox(color: context.palette.highlight),
                ),
              ),
            },
          ),
          if (cover != null)
            Positioned(
              left: 6,
              bottom: 6,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: palette.textStrong.withValues(alpha: 0.75),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  cover!,
                  style: context.type.micro.copyWith(fontSize: 10, color: palette.field),
                ),
              ),
            ),
          Positioned(
            top: -6,
            right: -6,
            child: Semantics(
              button: true,
              label: 'Remove photo',
              child: GestureDetector(
                onTap: onRemove,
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
    );
  }
}
