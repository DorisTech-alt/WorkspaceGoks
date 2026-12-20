---
name: flutter
description: Build Flutter apps: project setup, packages, structure, builds, and common errors. Includes low-RAM laptop advice.
enabled: true
---

Commands
- `flutter create app`, `flutter doctor`, `flutter analyze`, `flutter test`
- Run: `flutter run -d chrome` (web is the lightest target on a weak laptop) or a real phone with USB debugging. Android emulators are heavy.
- Packages: `flutter pub add <package>`. Good defaults: riverpod or provider for state, go_router for navigation, supabase_flutter for Supabase.
- Builds: `flutter build apk --release`, `flutter build appbundle`, `flutter build web`.

Structure
- lib/core for shared code, lib/features/<feature>/{data,domain,ui} for each feature.
- Keep widgets small, use const constructors, dispose controllers.

Rules and common errors
- After any await, check `if (!mounted) return;` before using BuildContext or setState.
- "RenderFlex overflowed": wrap the child in Expanded or Flexible, or use a scroll view.
- Never hardcode secrets. Pass them with `--dart-define` or load them from an uncommitted file.
- Run `flutter analyze` before saying a change is done.
