import 'package:flutter/material.dart';

import 'core/models/product.dart';
import 'core/theme/app_theme.dart';
import 'features/bag/presentation/bag_screen.dart';
import 'features/home/presentation/home_screen.dart';
import 'features/profile/presentation/profile_screen.dart';
import 'features/shop/presentation/shop_screen.dart';

class LumaApp extends StatefulWidget {
  const LumaApp({super.key});

  @override
  State<LumaApp> createState() => _LumaAppState();
}

class _LumaAppState extends State<LumaApp> {
  int _selectedIndex = 0;
  final List<Product> _bag = <Product>[];

  void _addToBag(Product product) {
    setState(() => _bag.add(product));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('${product.name} added to your bag'),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final pages = <Widget>[
      HomeScreen(
        onShop: () => setState(() => _selectedIndex = 1),
        onAddToBag: _addToBag,
      ),
      ShopScreen(onAddToBag: _addToBag),
      BagScreen(items: _bag),
      const ProfileScreen(),
    ];

    return MaterialApp(
      title: 'Luma Beauty',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: Scaffold(
        appBar: AppBar(
          title: const Text('luma.'),
          actions: <Widget>[
            IconButton(
              tooltip: 'Your bag',
              onPressed: () => setState(() => _selectedIndex = 2),
              icon: Badge(
                isLabelVisible: _bag.isNotEmpty,
                label: Text('${_bag.length}'),
                child: const Icon(Icons.shopping_bag_outlined),
              ),
            ),
            const SizedBox(width: 8),
          ],
        ),
        body: IndexedStack(index: _selectedIndex, children: pages),
        bottomNavigationBar: NavigationBar(
          selectedIndex: _selectedIndex,
          onDestinationSelected: (index) => setState(() => _selectedIndex = index),
          destinations: const <NavigationDestination>[
            NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Home'),
            NavigationDestination(icon: Icon(Icons.grid_view_outlined), selectedIcon: Icon(Icons.grid_view), label: 'Shop'),
            NavigationDestination(icon: Icon(Icons.shopping_bag_outlined), selectedIcon: Icon(Icons.shopping_bag), label: 'Bag'),
            NavigationDestination(icon: Icon(Icons.person_outline), selectedIcon: Icon(Icons.person), label: 'Profile'),
          ],
        ),
      ),
    );
  }
}
