import 'package:flutter/material.dart';

/// Tells the user a feature arrives in a later update, instead of a dead tap.
void showComingSoon(BuildContext context, String feature) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text('$feature is coming in a later update.')));
}
