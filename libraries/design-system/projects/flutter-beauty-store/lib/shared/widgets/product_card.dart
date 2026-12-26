import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../core/models/product.dart';
import '../../core/theme/app_theme.dart';

class ProductGrid extends StatelessWidget {
  const ProductGrid({required this.delegate, super.key});

  final SliverChildDelegate delegate;

  @override
  Widget build(BuildContext context) {
    final scale = MediaQuery.textScalerOf(context).scale(14) / 14;
    return SliverLayoutBuilder(builder: (context, constraints) {
      final width = constraints.crossAxisExtent;
      final columns = math.max(1, ((width + 12) / (164 * math.max(1.0, scale))).floor());
      final tileWidth = (width + 12) / columns - 12;
      return SliverGrid(
        delegate: delegate,
        gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: columns,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          mainAxisExtent: math.min(tileWidth / 1.12, 250.0) + 100 + 60 * scale,
        ),
      );
    });
  }
}

class ProductCard extends StatelessWidget {
  const ProductCard({
    required this.product,
    required this.onAdd,
    super.key,
  });

  final Product product;
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Expanded(
            child: Container(
              color: product.color,
              child: Stack(
                children: <Widget>[
                  Positioned(
                    right: -28,
                    top: -32,
                    child: Container(
                      width: 130,
                      height: 130,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: Colors.white.withValues(alpha: 0.28),
                      ),
                    ),
                  ),
                  Center(
                    child: Icon(
                      product.icon,
                      size: 58,
                      color: AppTheme.ink.withValues(alpha: 0.72),
                    ),
                  ),
                ],
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(13, 12, 13, 0),
            child: Text(
              product.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(13, 4, 13, 0),
            child: Text(
              product.description,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: AppTheme.muted, fontSize: 11, height: 1.35),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(13, 10, 8, 10),
            child: Row(
              children: <Widget>[
                  Expanded(child: Text('\$${product.price.toStringAsFixed(0)}', style: const TextStyle(fontWeight: FontWeight.w800))),
                IconButton.filledTonal(
                  tooltip: 'Add ${product.name} to bag',
                  onPressed: onAdd,
                  icon: const Icon(Icons.add, size: 18),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
