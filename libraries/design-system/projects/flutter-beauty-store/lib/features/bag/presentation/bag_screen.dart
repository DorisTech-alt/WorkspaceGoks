import 'package:flutter/material.dart';

import '../../../core/models/product.dart';
import '../../../core/theme/app_theme.dart';

class BagScreen extends StatelessWidget {
  const BagScreen({required this.items, super.key});

  final List<Product> items;

  @override
  Widget build(BuildContext context) {
    final total = items.fold<double>(0, (sum, product) => sum + product.price);

    if (items.isEmpty) {
      return const Center(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: <Widget>[
              const Icon(Icons.shopping_bag_outlined, size: 48, color: AppTheme.rose),
              const SizedBox(height: 14),
              const Text('Your bag is waiting', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
              const SizedBox(height: 7),
              const Text('Add something you love from the shop.', textAlign: TextAlign.center, style: TextStyle(color: AppTheme.muted)),
            ],
          ),
        ),
      );
    }

    return ListView(
      padding: const EdgeInsets.all(20),
      children: <Widget>[
        Text('Your bag · ${items.length}', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700)),
        const SizedBox(height: 12),
        ...items.map((product) => ListTile(
          contentPadding: EdgeInsets.zero,
          leading: CircleAvatar(backgroundColor: product.color, child: Icon(product.icon, color: AppTheme.ink)),
          title: Text(product.name),
          subtitle: Text(product.description),
          trailing: Text('\$ ${product.price.toStringAsFixed(0)}', style: const TextStyle(fontWeight: FontWeight.w700)),
        )),
        const Divider(height: 28),
        Row(
          children: <Widget>[
            const Expanded(child: Text('Sample total', style: TextStyle(fontWeight: FontWeight.w700))),
            Text('\$ ${total.toStringAsFixed(0)}', style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
          ],
        ),
        const SizedBox(height: 14),
        const Text('Demo only. Connect a secure checkout and payment provider before accepting orders.', style: TextStyle(color: AppTheme.muted, fontSize: 12)),
      ],
    );
  }
}
