# Windows code signing

Goks produces two Windows executables: the portable `Workbench.exe` and the `WorkbenchSetup.exe` installer. The Windows build can Authenticode-sign both files and verifies each signature before uploading the artifacts.

## Configure the signing certificate

Obtain a Windows code-signing certificate from a certificate authority that Windows trusts. Use a certificate issued to the publisher/company shown in the Goks product metadata. A self-signed certificate can be used for private testing, but it will not establish public publisher trust or remove normal SmartScreen reputation warnings.

The build uses two GitHub Actions repository secrets:

- `WINDOWS_SIGNING_PFX_BASE64`: the PFX file encoded as Base64.
- `WINDOWS_SIGNING_PFX_PASSWORD`: the password that protects the PFX private key.

On a Windows computer where the PFX file is stored, run this in PowerShell. It copies the Base64 text to your clipboard; it does not print the private key:

```powershell
$pfxPath = "C:\path\to\your-code-signing-certificate.pfx"
$pfxBytes = [System.IO.File]::ReadAllBytes($pfxPath)
[Convert]::ToBase64String($pfxBytes) | Set-Clipboard
```

In GitHub, open **Settings → Secrets and variables → Actions → New repository secret**. Create the two secrets above. Paste the clipboard value into `WINDOWS_SIGNING_PFX_BASE64` and enter the PFX password into `WINDOWS_SIGNING_PFX_PASSWORD`.

Do not commit the PFX file, password, Base64 value or private key to the repository. Keep a secure offline backup of the certificate and password.

## Build behavior

- Feature-branch builds continue when no certificate is configured. They log a warning and mark the artifacts as unsigned.
- A version-tag build such as `v1.4.1` fails before artifact upload if either secret is missing.
- When configured, the workflow signs the portable EXE and setup installer using SHA-256, requests a trusted RFC 3161 timestamp, then verifies both signatures with SignTool and Windows Authenticode APIs.
- A valid Authenticode signature confirms the file was signed by the certificate and has not changed since signing. Windows SmartScreen reputation is separate, so a newly issued certificate or new download may still receive a warning until reputation is established.

After adding the secrets, rerun the Windows workflow on a branch to verify the certificate and signing process before creating a release tag.
