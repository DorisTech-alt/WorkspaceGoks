import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:luma_beauty_store/app.dart';
import 'package:luma_beauty_store/features/shop/presentation/shop_screen.dart';
import 'package:luma_beauty_store/shared/widgets/product_card.dart';

void main() {
  testWidgets('shop fits a narrow phone and uses more columns on tablets', (tester) async {
    addTearDown(() => tester.binding.setSurfaceSize(null));
    for (final width in [320.0, 900.0]) {
      await tester.binding.setSurfaceSize(Size(width, 800));
      await tester.pumpWidget(MaterialApp(home: Scaffold(body: ShopScreen(onAddToBag: (_) {}))));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      final cards = find.byType(ProductCard);
      final first = tester.getTopLeft(cards.first);
      final other = tester.getTopLeft(cards.at(width == 320 ? 1 : 2));
      expect(other.dy, width == 320 ? greaterThan(first.dy) : equals(first.dy));
    }
  });

  testWidgets('store opens with navigation and featured products', (tester) async {
    await tester.pumpWidget(const LumaApp());

    expect(find.text('luma.'), findsOneWidget);
    expect(find.text('Home'), findsOneWidget);
    expect(find.text('Shop'), findsOneWidget);
    expect(find.text('Bag'), findsOneWidget);
    expect(find.text('Profile'), findsOneWidget);
    expect(find.text('Feel good in\nyour own skin.'), findsOneWidget);
    expect(find.text('Everyday favourites'), findsOneWidget);
  });

  testWidgets('shop navigation adds a product to the bag', (tester) async {
    await tester.pumpWidget(const LumaApp());

    await tester.tap(find.text('Shop').last);
    await tester.pumpAndSettle();
    final addCloudCleanser = find.byTooltip('Add Cloud Cleanser to bag');
    await tester.ensureVisible(addCloudCleanser);
    await tester.pumpAndSettle();
    await tester.tap(addCloudCleanser);
    await tester.pumpAndSettle();

    await tester.tap(find.text('Bag').last);
    await tester.pumpAndSettle();
    expect(find.text('Your bag · 1'), findsOneWidget);
    expect(find.textContaining('Sample total'), findsOneWidget);
  });
}
