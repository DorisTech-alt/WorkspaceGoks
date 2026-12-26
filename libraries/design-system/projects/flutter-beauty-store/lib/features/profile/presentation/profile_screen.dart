import 'package:flutter/material.dart';

import '../../../core/theme/app_theme.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(20),
      children: <Widget>[
        const Text('Your Luma space', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700, letterSpacing: -1)),
        const SizedBox(height: 6),
        const Text('A place for the little things that make your routine yours.', style: TextStyle(color: AppTheme.muted)),
        const SizedBox(height: 20),
        const Card(child: ListTile(leading: Icon(Icons.local_shipping_outlined), title: Text('Delivery information'), subtitle: Text('Add your store delivery policy here.'))),
        const Card(child: ListTile(leading: Icon(Icons.favorite_border), title: Text('Saved favourites'), subtitle: Text('Connect customer accounts to save favourites.'))),
        const Card(child: ListTile(leading: Icon(Icons.support_agent), title: Text('Contact support'), subtitle: Text('Replace this with your real support details.'))),
      ],
    );
  }
}
