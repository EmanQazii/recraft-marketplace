import 'package:flutter/widgets.dart';

/// A [Hero] when [tag] is set, otherwise just [child]. A tag may appear only once per
/// screen, so cards repeated elsewhere on the page pass null.
class HeroMaybe extends StatelessWidget {
  const HeroMaybe({super.key, required this.tag, required this.child});

  final Object? tag;
  final Widget child;

  @override
  Widget build(BuildContext context) => tag == null ? child : Hero(tag: tag!, child: child);
}
