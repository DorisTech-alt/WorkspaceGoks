import 'package:flutter/material.dart';

import '../../../core/models/product.dart';
import '../../../core/theme/app_theme.dart';
import '../../../shared/widgets/product_card.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({
    required this.onShop,
    required this.onAddToBag,
    super.key,
  });

  final VoidCallback onShop;
  final ValueChanged<Product> onAddToBag;

  @override
  Widget build(BuildContext context) {
    return CustomScrollView(
      slivers: <Widget>[
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
          sliver: SliverToBoxAdapter(
            child: Container(
              padding: const EdgeInsets.all(24),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(24),
                gradient: const LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: <Color>[Color(0xFFF1DFD8), Color(0xFFE5C6BA)],
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  const Text(
                    'SKIN, SOFTLY.',
                    style: TextStyle(fontSize: 10, letterSpacing: 2.2, fontWeight: FontWeight.w800, color: AppTheme.rose),
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'Feel good in\nyour own skin.',
                    style: TextStyle(fontSize: 38, height: 1.02, letterSpacing: -1.8, fontWeight: FontWeight.w600, color: AppTheme.ink),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    'Thoughtful skincare for real routines and everyday glow.',
                    style: TextStyle(color: AppTheme.ink.withValues(alpha: 0.72), height: 1.45),
                  ),
                  const SizedBox(height: 18),
                  FilledButton(
                    onPressed: onShop,
                    child: const Text('Shop the collection'),
                  ),
                  const SizedBox(height: 10),
                  const Row(
                    children: <Widget>[
                      Icon(Icons.spa_outlined, size: 16, color: AppTheme.rose),
                      SizedBox(width: 7),
                      Text('Simple rituals. Considered essentials.', style: TextStyle(fontSize: 11, color: AppTheme.muted)),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 12),
          sliver: SliverToBoxAdapter(
            child: Row(
              children: <Widget>[
                const Expanded(
                  child: Text('Everyday favourites', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, letterSpacing: -0.6)),
                ),
                TextButton(onPressed: onShop, child: const Text('View all')),
              ],
            ),
          ),
        ),
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 28),
          sliver: SliverGrid(
            delegate: SliverChildBuilderDelegate(
              (context, index) => ProductCard(
                product: sampleProducts[index],
                onAdd: () => onAddToBag(sampleProducts[index]),
              ),
              childCount: sampleProducts.take(2).length,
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
