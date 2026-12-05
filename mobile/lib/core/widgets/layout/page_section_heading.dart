import 'package:flutter/material.dart';

import 'section_header.dart';

/// A [SectionHeader] with the spacing it has between sections of a scrolling page
/// (the workspaces' "Overview", "Quick Actions", "My Listings").
class PageSectionHeading extends StatelessWidget {
  const PageSectionHeading(this.title, {super.key, this.action, this.onAction});

  final String title;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 18, bottom: 8),
    child: SizedBox(
      height: 30,
      child: SectionHeader(title: title, action: action, onAction: onAction),
    ),
  );
}
