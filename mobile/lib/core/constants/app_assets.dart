/// Paths of bundled assets. Reference these, never string literals, so a moved file is a
/// one-line change.
abstract final class AppAssets {
  static const _brand = 'assets/images/brand';
  static const _welcome = 'assets/images/welcome';
  static const _icons = 'assets/icons';

  /// The ReCraft logo: the R mark (a timber plank and an olive and terracotta R) on its own,
  /// and the mark with the wordmark, for light and dark grounds.
  static const recraftMark = '$_brand/recraft_mark.svg';
  static const recraftLockup = '$_brand/recraft_lockup.svg';
  static const recraftLockupOnDark = '$_brand/recraft_lockup_on_dark.svg';
  static const recraftWordmark = '$_brand/recraft_wordmark.svg';
  static const recraftWordmarkOnDark = '$_brand/recraft_wordmark_on_dark.svg';

  // Line icons (24 px, olive stroke; recoloured from the palette by AppIcon).
  static const iconBack = '$_icons/back_arrow.svg';
  static const iconEye = '$_icons/eye.svg';
  static const iconEyeOff = '$_icons/eye_off.svg';
  static const iconArrowLeft = '$_icons/arrow_left.svg';
  static const iconChevronRight = '$_icons/chevron_right.svg';
  static const iconBell = '$_icons/bell.svg';
  static const iconStore = '$_icons/store.svg';
  static const iconTool = '$_icons/tool.svg';
  static const iconCheck = '$_icons/check.svg';
  static const iconBox = '$_icons/box.svg';
  static const iconAlert = '$_icons/alert.svg';
  static const iconChat = '$_icons/chat.svg';
  static const iconSend = '$_icons/send.svg';

  // Provider roles (Figma "Choose role" illustrations, 56 px).
  static const _roles = 'assets/images/roles';
  static const roleSeller = '$_roles/seller.svg';
  static const roleCraftsman = '$_roles/craftsman.svg';
  static const roleBoth = '$_roles/both.svg';

  static const iconHeart = '$_icons/heart.svg';
  static const iconSearch = '$_icons/search.svg';
  static const iconSliders = '$_icons/sliders.svg';
  static const iconPin = '$_icons/pin.svg';
  static const iconChevronDown = '$_icons/chevron_down.svg';

  // Hand-drawn category art (Figma "ReCraft / Category art").
  static const _categories = 'assets/images/categories';
  static const categoryArt = [
    '$_categories/board.svg',
    '$_categories/saw.svg',
    '$_categories/crate.svg',
    '$_categories/tiles.svg',
  ];
  static const flourish = '$_categories/flourish.svg';

  // Bottom navigation.
  static const navExplore = '$_icons/nav_explore.svg';
  static const navPlan = '$_icons/nav_plan.svg';
  static const navActivity = '$_icons/nav_activity.svg';
  static const navChat = '$_icons/nav_chat.svg';
  static const navStudio = '$_icons/nav_studio.svg';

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
