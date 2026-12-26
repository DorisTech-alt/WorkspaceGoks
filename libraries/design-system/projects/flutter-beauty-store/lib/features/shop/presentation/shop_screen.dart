import 'package:flutter/material.dart';

import '../../../core/models/product.dart';
import '../../../shared/widgets/product_card.dart';

class ShopScreen extends StatelessWidget {
  const ShopScreen({required this.onAddToBag, super.key});

  final ValueChanged<Product> onAddToBag;

  @override
  Widget build(BuildContext context) {
    return CustomScrollView(
      slivers: <Widget>[
        const SliverPadding(
          padding: EdgeInsets.fromLTRB(20, 18, 20, 6),
          sliver: SliverToBoxAdapter(
            child: Text('The Luma edit', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700, letterSpacing: -1)),
          ),
        ),
        const SliverPadding(
          padding: EdgeInsets.symmetric(horizontal: 20),
          sliver: SliverToBoxAdapter(
            child: Text('Simple essentials made for your everyday routine.', style: TextStyle(color: Color(0xFF786F69))),
          ),
        ),
        SliverPadding(
          padding: const EdgeInsets.all(20),
          sliver: SliverGrid(
            delegate: SliverChildBuilderDelegate(
              (context, index) => ProductCard(
                product: sampleProducts[index],
                onAdd: () => onAddToBag(sampleProducts[index]),
              ),
              childCount: sampleProducts.length,
            ),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              childAspectRatio: 0.66,
            ),
          ),
        ),
      ],
    );
  }
}
