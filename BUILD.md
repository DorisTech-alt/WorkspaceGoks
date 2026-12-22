

## Signed Android releases and safe updates

The Android companion has a dedicated **Signed Android companion release** workflow at `.github/workflows/android-release.yml`. It creates a production-signed APK and publishes each version as a separate, immutable GitHub Release. Existing release assets are never overwritten. The APK package ID remains `com.gokstech.workspacegoks.companion`; release version codes are generated from the GitHub Actions run number and increase on each run. The workflow verifies the APK signature, package ID, version code and version name before publishing it. Each release includes a SHA-256 checksum and a versioned 90-day Actions artifact.

### One-time signing setup (required before the first signed release)

A release signing key is a permanent app identity. Generate it once on a trusted, backed-up computer and keep the original keystore and recovery copy safe. Never regenerate it for an update and never commit it to Git.

On a computer with Java's `keytool`, run:

```bash
keytool -genkeypair -v -keystore workspacegoks-release.jks -alias workspacegoks -keyalg RSA -keysize 4096 -validity 10000
base64 -w 0 workspacegoks-release.jks
```

Copy the base64 output securely, then add these repository Actions secrets under **Settings → Secrets and variables → Actions → New repository secret**:

- `ANDROID_KEYSTORE_BASE64`: the complete base64 output
- `ANDROID_KEYSTORE_PASSWORD`: the keystore password
- `ANDROID_KEY_ALIAS`: `workspacegoks` (or the alias selected during key generation)
- `ANDROID_KEY_PASSWORD`: the key password

Do not paste passwords or keystore contents into issues, chat, source files or workflow logs. Keep an offline backup of the original `.jks` file. Losing the private key prevents future APKs from updating installations signed with it.

### Publishing updates

After configuring the four secrets, publish a new unique tag such as `android-v1.1.1`, or run **Actions → Signed Android companion release → Run workflow** and supply a new tag and version name. Each release is a separate GitHub Release with its own APK and checksum. Download the APK from that release and install it over the existing release-signed app. Android should update the app in place and retain app data.

The previous CI APK was a **debug build** with a different package ID (`com.gokstech.workspacegoks.companion.debug`) and a debug signing certificate. Android treats that as a separate app; it cannot be upgraded in place to the production release package. Install the first production-signed APK once as a separate app. From that first signed release onward, keep the same keystore and package ID for every update. Never uninstall the production app to update it.

The signing workflow cannot publish until the repository owner configures the four Actions secrets. GitHub's connected repository integration does not expose secret-write access, so this one-time credential setup must be completed in the repository settings by an owner.
