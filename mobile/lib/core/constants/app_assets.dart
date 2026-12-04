/// Paths of bundled assets. Reference these, never string literals, so a moved file is a
/// one-line change.
abstract final class AppAssets {
  static const _brand = 'assets/images/brand';
  static const _welcome = 'assets/images/welcome';
  static const _icons = 'assets/icons';

  static const timberMarkSprite = '$_brand/timber_mark_sprite.png';

  // Line icons (24 px, olive stroke; recoloured from the palette by AppIcon).
  static const iconBack = '$_icons/back_arrow.svg';
  static const iconEye = '$_icons/eye.svg';
  static const iconEyeOff = '$_icons/eye_off.svg';

  // Welcome still life, one file per layer (exported from Figma).
  static const organicBackdrop = '$_welcome/organic_backdrop.svg';
  static const furniture = '$_welcome/furniture.svg';
  static const tallOffcut = '$_welcome/tall_offcut.svg';
  static const middleOffcut = '$_welcome/middle_offcut.svg';
  static const shortOffcut = '$_welcome/short_offcut.svg';
  static const oliveBranches = '$_welcome/olive_branches.svg';
  static const terracottaPot = '$_welcome/terracotta_pot.svg';
  static const bottomTile = '$_welcome/bottom_tile.svg';
  static const middleTile = '$_welcome/middle_tile.svg';
  static const patternedTopTile = '$_welcome/patterned_top_tile.svg';
  static const handPlane = '$_welcome/hand_plane.svg';
  static const paintBrush = '$_welcome/paint_brush.svg';
}
