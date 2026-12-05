import 'package:flutter/material.dart';

import '../../../../core/constants/app_assets.dart';
import '../../../../core/motion/motion.dart';
import '../../../../core/theme/theme_context.dart';
import '../../../../core/theme/tokens/app_dimens.dart';
import '../../../../core/widgets/icons/app_icon.dart';
import '../../chat_strings.dart';

/// Figma "Message composer": a cream pill to write in and the round sand send button,
/// which lights up once there is something to send.
class MessageComposer extends StatefulWidget {
  const MessageComposer({super.key, required this.onSend});

  final ValueChanged<String> onSend;

  @override
  State<MessageComposer> createState() => _MessageComposerState();
}

class _MessageComposerState extends State<MessageComposer> {
  final _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _send() {
    final text = _controller.text.trim();
    if (text.isEmpty) return;
    widget.onSend(text);
    _controller.clear();
  }

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final style = context.type.label.copyWith(height: 1.24, color: palette.textStrong);
    return ColoredBox(
      color: palette.background,
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.pageGutter, 6, AppSpacing.pageGutter, 8),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: Container(
                  constraints: const BoxConstraints(minHeight: 43),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
                  decoration: BoxDecoration(
                    color: palette.field,
                    borderRadius: BorderRadius.circular(23),
                    border: Border.all(color: palette.line),
                  ),
                  alignment: Alignment.centerLeft,
                  child: TextField(
                    controller: _controller,
                    minLines: 1,
                    maxLines: 5,
                    maxLength: 2000,
                    textCapitalization: TextCapitalization.sentences,
                    style: style.copyWith(fontWeight: FontWeight.w400),
                    onSubmitted: (_) => _send(),
                    decoration: InputDecoration(
                      hintText: ChatStrings.write,
                      hintStyle: style,
                      counterText: '',
                      filled: false,
                      isDense: true,
                      contentPadding: const EdgeInsets.symmetric(vertical: 8),
                      border: InputBorder.none,
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 7),
              ValueListenableBuilder(
                valueListenable: _controller,
                builder: (context, value, _) {
                  final ready = value.text.trim().isNotEmpty;
                  return AnimatedScale(
                    scale: ready ? 1 : 0.92,
                    duration: AppMotion.fast,
                    child: PressScale(
                      pressedScale: 0.9,
                      child: Material(
                        color: ready ? palette.sand : palette.sand.withValues(alpha: 0.55),
                        shape: CircleBorder(side: BorderSide(color: palette.line)),
                        child: InkWell(
                          customBorder: const CircleBorder(),
                          onTap: ready ? _send : null,
                          child: Tooltip(
                            message: ChatStrings.send,
                            child: SizedBox.square(
                              dimension: 43,
                              child: Center(
                                child: AppIcon(
                                  AppAssets.iconSend,
                                  size: 20,
                                  color: palette.textStrong,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  );
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
