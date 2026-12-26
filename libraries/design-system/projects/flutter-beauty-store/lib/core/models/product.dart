import 'package:flutter/material.dart';

class Product {
  const Product({
    required this.name,
    required this.description,
    required this.price,
    required this.color,
    required this.icon,
  });

  final String name;
  final String description;
  final double price;
  final Color color;
  final IconData icon;
}

const List<Product> sampleProducts = <Product>[
  Product(
    name: 'Cloud Cleanser',
    description: 'Gentle daily face wash',
    price: 24,
    color: Color(0xFFE8D8D2),
    icon: Icons.water_drop_outlined,
  ),
  Product(
    name: 'Dew Serum',
    description: 'A little everyday hydration',
    price: 32,
    color: Color(0xFFF0D9C9),
    icon: Icons.spa_outlined,
  ),
  Product(
    name: 'Soft Cream',
    description: 'Comforting daily moisturiser',
    price: 28,
    color: Color(0xFFE1DCE8),
    icon: Icons.favorite_border,
  ),
  Product(
    name: 'Calm Mist',
    description: 'A fresh moment for your skin',
    price: 19,
    color: Color(0xFFDCE6DB),
    icon: Icons.local_florist_outlined,
  ),
];
