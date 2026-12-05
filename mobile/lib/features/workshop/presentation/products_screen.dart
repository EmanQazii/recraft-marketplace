import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_routes.dart';
import '../../../core/motion/motion.dart';
import '../../../core/network/api_exception.dart';
import '../../../core/theme/theme_context.dart';
import '../../../core/theme/tokens/app_dimens.dart';
import '../../../core/widgets/buttons/app_button.dart';
import '../../../core/widgets/feedback/empty_state.dart';
import '../../../core/widgets/feedback/skeleton.dart';
import '../../../core/widgets/inputs/search_field.dart';
import '../../../core/widgets/layout/bottom_action_area.dart';
import '../../../core/widgets/navigation/app_bars.dart';
import '../../../core/widgets/selection/segmented_tabs.dart';
import '../../account/application/capabilities_provider.dart';
import '../../explore/explore_strings.dart';
import '../../seller/domain/seller_listing.dart';
import '../../seller/presentation/widgets/listing_cards.dart';
import '../../seller/seller_strings.dart';
import '../application/workshop_providers.dart';
import '../domain/showcase.dart';
import '../workshop_strings.dart';
import 'widgets/product_options.dart';

/// Figma "ReCraft · My Product Listings" (183:1877), moved from the Seller Workspace because
/// products are a craftsman's in the backend (`GET /craftsmen/me/products`). Same tabs,
/// search and options as the material listings, plus Restock.
class ProductsScreen extends ConsumerStatefulWidget {
  const ProductsScreen({super.key});

  @override
  ConsumerState<ProductsScreen> createState() => _ProductsScreenState();
}

class _ProductsScreenState extends ConsumerState<ProductsScreen> {
  ListingFilter _filter = ListingFilter.all;
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final palette = context.palette;
    final products = ref.watch(myProductsProvider(_filter));
    final active = ref.watch(capabilitiesProvider).value?.craftsman.active ?? true;
    const padding = EdgeInsets.fromLTRB(
      AppSpacing.pageGutter,
      AppSpacing.xs,
      AppSpacing.pageGutter,
      AppSpacing.lg,
    );

    final Widget body = switch (products) {
      AsyncData(:final value) => _list(value, padding),
      AsyncError(:final error) => ListView(
        children: [
          const SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.cloud_off_outlined,
            title: ExploreStrings.loadFailed,
            message: error is ApiException ? error.message : '',
            action: AppButton.secondary(
              label: ExploreStrings.retry,
              expand: false,
              onPressed: () => ref.invalidate(myProductsProvider(_filter)),
            ),
          ),
        ],
      ),
      _ => ListView.separated(
        padding: padding,
        itemCount: 2,
        separatorBuilder: (_, _) => const SizedBox(height: 14),
        itemBuilder: (_, _) => const Skeleton(height: 290, radius: 16),
      ),
    };

    return Scaffold(
      appBar: const AppHeaderBar(title: WorkshopStrings.productsTitle),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.pageGutter,
              AppSpacing.xs,
              AppSpacing.pageGutter,
              AppSpacing.sm,
            ),
            child: Column(
              children: [
                SearchField(
                  hint: WorkshopStrings.searchProducts,
                  onChanged: (v) => setState(() => _query = v),
                ),
                const SizedBox(height: 10),
                SegmentedTabs(
                  labels: SellerStrings.tabs,
                  selected: _filter.index,
                  onChanged: (i) => setState(() => _filter = ListingFilter.values[i]),
                ),
              ],
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              color: palette.primary,
              backgroundColor: palette.field,
              onRefresh: () => ref.refresh(myProductsProvider(_filter).future),
              child: AnimatedSwitcher(
                duration: AppMotion.medium,
                child: KeyedSubtree(key: ValueKey(_filter), child: body),
              ),
            ),
          ),
        ],
      ),
      bottomNavigationBar: active
          ? BottomActionArea(
              child: AppButton.primary(
                label: WorkshopStrings.addProduct,
                onPressed: () => context.push(AppRoutes.newProduct),
              ),
            )
          : null,
    );
  }

  Widget _list(List<CraftsmanProduct> all, EdgeInsets padding) {
    final q = _query.trim().toLowerCase();
    final shown = q.isEmpty ? all : all.where((p) => p.title.toLowerCase().contains(q)).toList();
    if (shown.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: AppSpacing.xxl),
          EmptyState(
            icon: Icons.chair_outlined,
            title: WorkshopStrings.noProductsTitle,
            message: WorkshopStrings.noProductsBody,
          ),
        ],
      );
    }
    return ListView.separated(
      padding: padding,
      itemCount: shown.length,
      separatorBuilder: (_, _) => const SizedBox(height: 14),
      itemBuilder: (context, i) {
        final p = shown[i];
        return Entrance(
          key: ValueKey(p.id),
          delay: AppMotion.staggered(i.clamp(0, 6)),
          child: InventoryCard(
            wide: true,
            title: p.title,
            price: WorkshopStrings.eachPrice(p.price),
            stock: '${p.categoryName} · ${WorkshopStrings.inStock(p.quantity)}',
            status: p.status,
            coverUrl: p.photos.firstOrNull?.url,
            rejectionReason: p.rejectionReason,
            missingForSubmit: p.missingForSubmit,
            onEdit: p.can('edit') ? () => context.push(AppRoutes.editProduct(p.id)) : null,
            onOptions: productOptions(p).isEmpty ? null : () => openProductOptions(context, ref, p),
          ),
        );
      },
    );
  }
}
