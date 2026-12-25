import 'package:flutter_test/flutter_test.dart';
import 'package:luma_beauty_store/app.dart';

void main() {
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
