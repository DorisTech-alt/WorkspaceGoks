package com.gokstech.workspacegoks.companion;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.ClipboardManager;
import android.content.ClipData;
import android.content.Intent;
import android.graphics.Typeface;
import android.graphics.Insets;
import android.net.Uri;
import android.net.http.SslCertificate;
import android.net.http.SslError;
import android.os.Bundle;
import android.os.Build;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.JavascriptInterface;
import android.webkit.SslErrorHandler;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.Locale;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSession;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;
import java.util.Base64;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

public final class MainActivity extends Activity {
    private static final String PREFS = "workspacegoks_companion";
    private static final String TOKEN_KEY = "encrypted_session";
    private static final String IP_KEY = "paired_laptop_ip";
    private static final String PORT_KEY = "paired_laptop_port";
    private static final String FINGERPRINT_KEY = "pinned_laptop_fingerprint";
    private static final String KEY_ALIAS = "WorkspaceGoks.Companion.SessionKey";
    private static final int DEFAULT_PORT = 8766;
    private String activeFingerprint = "";

    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private SharedPreferences preferences;
    private LinearLayout root;
    private WebView webView;
    private TextView connectionStatus;
    private EditText ipInput;
    private EditText pinInput;
    private Button connectButton;
    private int activePort = DEFAULT_PORT;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        preferences = getSharedPreferences(PREFS, MODE_PRIVATE);
        getWindow().setStatusBarColor(0xFF102B35);
        getWindow().setNavigationBarColor(0xFF102B35);
        showConnectScreen();
    }


    private void applySafeAreaInsets(View target) {
        final int initialLeft = target.getPaddingLeft();
        final int initialTop = target.getPaddingTop();
        final int initialRight = target.getPaddingRight();
        final int initialBottom = target.getPaddingBottom();
        target.setOnApplyWindowInsetsListener((view, windowInsets) -> {
            int left;
            int top;
            int right;
            int bottom;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                Insets bars = windowInsets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                Insets keyboard = windowInsets.getInsets(WindowInsets.Type.ime());
                left = bars.left;
                top = bars.top;
                right = bars.right;
                bottom = Math.max(bars.bottom, keyboard.bottom);
            } else {
                left = windowInsets.getSystemWindowInsetLeft();
                top = windowInsets.getSystemWindowInsetTop();
                right = windowInsets.getSystemWindowInsetRight();
                bottom = windowInsets.getSystemWindowInsetBottom();
            }
            view.setPadding(
                initialLeft + left,
                initialTop + top,
                initialRight + right,
                initialBottom + bottom);
            return windowInsets;
        });
        target.requestApplyInsets();
    }

    private int dp(float value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private TextView text(String value, float size, int colour) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(colour);
        return view;
    }

    private LinearLayout column() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        return layout;
    }

    private LinearLayout.LayoutParams params(int width, int height) {
        return new LinearLayout.LayoutParams(width, height);
    }

    private Button button(String label) {
        Button view = new Button(this);
        view.setText(label);
        view.setAllCaps(false);
        view.setTextSize(15);
        return view;
    }

    private EditText input(String hint, int type) {
        EditText field = new EditText(this);
        field.setSingleLine(true);
        field.setTextSize(16);
        field.setHint(hint);
        field.setInputType(type);
        field.setPadding(dp(14), dp(12), dp(14), dp(12));
        return field;
    }

    private void showConnectScreen() {
        webView = null;
        root = column();
        root.setBackgroundColor(0xFFF4F7F8);

        ScrollView scroll = new ScrollView(this);
        LinearLayout page = column();
        page.setPadding(dp(24), dp(34), dp(24), dp(30));

        TextView brand = text("WORKSPACEGOKS", 13, 0xFF176A80);
        brand.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        page.addView(brand);

        TextView title = text("Connect to your laptop", 29, 0xFF102B35);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        LinearLayout.LayoutParams titleParams = params(-1, -2);
        titleParams.topMargin = dp(18);
        page.addView(title, titleParams);

        TextView intro = text(
            "Use the companion to open the Workbench running on your Windows laptop. " +
            "Both devices must be on the same trusted private Wi-Fi network.",
            15, 0xFF52656C);
        intro.setLineSpacing(dp(4), 1f);
        LinearLayout.LayoutParams introParams = params(-1, -2);
        introParams.topMargin = dp(10);
        page.addView(intro, introParams);

        LinearLayout card = column();
        card.setPadding(dp(16), dp(16), dp(16), dp(16));
        card.setBackgroundColor(0xFFFFFFFF);
        LinearLayout.LayoutParams cardParams = params(-1, -2);
        cardParams.topMargin = dp(24);
        page.addView(card, cardParams);

        TextView laptopLabel = text("Laptop IPv4 address", 13, 0xFF314A53);
        laptopLabel.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        card.addView(laptopLabel);

        ipInput = input("https://192.168.1.20:8766", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        String savedIp = preferences.getString(IP_KEY, "");
        if (!savedIp.isEmpty()) ipInput.setText(savedIp);
        LinearLayout.LayoutParams fieldParams = params(-1, -2);
        fieldParams.topMargin = dp(5);
        card.addView(ipInput, fieldParams);

        TextView pinLabel = text("Six-digit pairing code", 13, 0xFF314A53);
        pinLabel.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        LinearLayout.LayoutParams pinLabelParams = params(-1, -2);
        pinLabelParams.topMargin = dp(18);
        card.addView(pinLabel, pinLabelParams);

        pinInput = input("Enter the code shown in Workbench", InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        pinInput.setFilters(new InputFilter[]{new InputFilter.LengthFilter(6)});
        LinearLayout.LayoutParams pinParams = params(-1, -2);
        pinParams.topMargin = dp(5);
        card.addView(pinInput, pinParams);

        connectButton = button("Connect to my laptop");
        LinearLayout.LayoutParams connectParams = params(-1, -2);
        connectParams.topMargin = dp(20);
        card.addView(connectButton, connectParams);
        connectButton.setOnClickListener(v -> confirmLaptopAccess());

        Button reopen = button("Open my paired laptop");
        LinearLayout.LayoutParams reopenParams = params(-1, -2);
        reopenParams.topMargin = dp(8);
        card.addView(reopen, reopenParams);
        String rememberedIp = preferences.getString(IP_KEY, "");
        String rememberedToken = readToken();
        String rememberedFingerprint = readFingerprint();
        activePort = preferences.getInt(PORT_KEY, DEFAULT_PORT);
        reopen.setEnabled(!rememberedIp.isEmpty() && rememberedToken != null
            && rememberedFingerprint != null && !rememberedFingerprint.isEmpty());
        reopen.setOnClickListener(v -> openLaptop(rememberedIp, activePort, rememberedToken, rememberedFingerprint));

        connectionStatus = text(
            "On your laptop: open Workbench → Connections → Enable phone pairing. Enter the HTTPS address and compare the SHA-256 fingerprint before sending the pairing code.",
            13, 0xFF60747B);
        connectionStatus.setLineSpacing(dp(3), 1f);
        LinearLayout.LayoutParams statusParams = params(-1, -2);
        statusParams.topMargin = dp(16);
        card.addView(connectionStatus, statusParams);
        String savedFingerprint = preferences.getString(FINGERPRINT_KEY, "");
        if (readToken() != null && savedFingerprint.isEmpty()) {
            connectionStatus.setText("Your saved session predates encrypted pairing. On the laptop, disable and re-enable phone pairing, then pair again using HTTPS and the displayed certificate fingerprint.");
        }

        TextView privacy = text(
            "The companion uses HTTPS with a certificate fingerprint you compare against the laptop before pairing. " +
            "Only use this with the fingerprint displayed in Workbench. The phone receives no broad storage, contacts or location permission.",
            13, 0xFF60747B);
        privacy.setLineSpacing(dp(4), 1f);
        LinearLayout.LayoutParams privacyParams = params(-1, -2);
        privacyParams.topMargin = dp(18);
        page.addView(privacy, privacyParams);

        TextView footer = text("WorkspaceGoks Companion · Private laptop pairing", 11, 0xFF7D8D92);
        footer.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams footerParams = params(-1, -2);
        footerParams.topMargin = dp(28);
        page.addView(footer, footerParams);

        scroll.addView(page);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, -1));
        setContentView(root);
        applySafeAreaInsets(root);
    }

    private void confirmLaptopAccess() {
        String rawAddress = ipInput.getText().toString().trim();
        String ip = rawAddress;
        int port = DEFAULT_PORT;
        try {
            if (rawAddress.contains("://")) {
                Uri parsed = Uri.parse(rawAddress);
                if (!"https".equalsIgnoreCase(parsed.getScheme())
                    || parsed.getUserInfo() != null
                    || (parsed.getPath() != null && !parsed.getPath().isEmpty() && !"/".equals(parsed.getPath()))
                    || parsed.getQuery() != null || parsed.getFragment() != null) {
                    throw new IllegalArgumentException("Enter the HTTPS address shown by Workbench, without a path or query.");
                }
                ip = parsed.getHost();
                port = parsed.getPort() > 0 ? parsed.getPort() : DEFAULT_PORT;
            } else {
                int separator = rawAddress.lastIndexOf(':');
                if (separator > 0) {
                    ip = rawAddress.substring(0, separator).trim();
                    port = Integer.parseInt(rawAddress.substring(separator + 1).trim());
                }
            }
        } catch (Exception ignored) {
            ip = "";
            port = -1;
        }
        String code = pinInput.getText().toString().trim();
        if (!isPrivateIpv4(ip) || port < 1 || port > 65535) {
            connectionStatus.setText("Enter a private IPv4 address from your laptop's Workbench pairing screen.");
            return;
        }
        if (!code.matches("[0-9]{6}")) {
            connectionStatus.setText("Enter the six-digit pairing code displayed on your laptop.");
            return;
        }
        final String selectedIp = ip;
        final int selectedPort = port;
        new AlertDialog.Builder(this)
            .setTitle("Inspect laptop identity")
            .setMessage("Before sending your pairing code, the companion will read the laptop's public TLS certificate fingerprint. You must compare it with the fingerprint shown in Workbench Connections.")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Read fingerprint", (dialog, which) -> inspectLaptopIdentity(selectedIp, selectedPort, code))
            .show();
    }

    private boolean isPrivateIpv4(String value) {
        try {
            if (!value.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}")) return false;
            InetAddress address = InetAddress.getByName(value);
            return address instanceof Inet4Address
                && address.isSiteLocalAddress()
                && !address.isLoopbackAddress()
                && !address.isLinkLocalAddress()
                && !address.isMulticastAddress();
        } catch (Exception ex) {
            return false;
        }
    }

    private void inspectLaptopIdentity(String ip, int port, String code) {
        connectButton.setEnabled(false);
        connectionStatus.setText("Reading the public laptop certificate. No pairing code is sent yet…");
        network.execute(() -> {
            try {
                String fingerprint = inspectLaptopFingerprint(ip, port);
                runOnUiThread(() -> new AlertDialog.Builder(this)
                    .setTitle("Compare laptop fingerprint")
                    .setMessage("SHA-256 certificate fingerprint:\n\n" + fingerprint +
                        "\n\nCompare every group with the fingerprint shown on the laptop in Workbench → Connections. Only continue when they match exactly.")
                    .setNegativeButton("Cancel", (dialog, which) -> connectButton.setEnabled(true))
                    .setPositiveButton("Fingerprint matches", (dialog, which) ->
                        pairWithLaptop(ip, port, code, fingerprint))
                    .setOnCancelListener(dialog -> connectButton.setEnabled(true))
                    .show());
            } catch (Exception ex) {
                runOnUiThread(() -> {
                    connectionStatus.setText("Could not inspect the laptop's HTTPS certificate: " + ex.getMessage() +
                        "\nCheck the HTTPS port, Wi-Fi and Windows Firewall.");
                    connectButton.setEnabled(true);
                });
            }
        });
    }

    private SSLContext trustAllContext() throws Exception {
        X509TrustManager trustAll = new X509TrustManager() {
            @Override public void checkClientTrusted(X509Certificate[] chain, String authType) { }
            @Override public void checkServerTrusted(X509Certificate[] chain, String authType) { }
            @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        };
        SSLContext context = SSLContext.getInstance("TLS");
        context.init(null, new TrustManager[]{trustAll}, new SecureRandom());
        return context;
    }

    private String certificateFingerprint(byte[] encodedCertificate) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(encodedCertificate);
        StringBuilder result = new StringBuilder();
        for (int i = 0; i < digest.length; i++) {
            if (i > 0) result.append(':');
            result.append(String.format(Locale.US, "%02X", digest[i] & 0xFF));
        }
        return result.toString();
    }

    private String inspectLaptopFingerprint(String ip, int port) throws Exception {
        // This trust-on-first-use handshake sends no HTTP request, cookie or pairing code.
        SSLContext context = trustAllContext();
        try (SSLSocket socket = (SSLSocket) context.getSocketFactory().createSocket()) {
            socket.connect(new InetSocketAddress(ip, port), 7000);
            socket.setSoTimeout(7000);
            socket.startHandshake();
            Certificate[] chain = socket.getSession().getPeerCertificates();
            if (chain.length == 0) throw new CertificateException("Laptop did not present a certificate.");
            return certificateFingerprint(chain[0].getEncoded());
        }
    }

    private SSLContext pinnedSslContext(String expectedFingerprint) throws Exception {
        X509TrustManager pinned = new X509TrustManager() {
            @Override public void checkClientTrusted(X509Certificate[] chain, String authType) { }
            @Override public void checkServerTrusted(X509Certificate[] chain, String authType) throws CertificateException {
                if (chain == null || chain.length == 0) {
                    throw new CertificateException("Laptop did not present a certificate.");
                }
                try {
                    String actual = certificateFingerprint(chain[0].getEncoded());
                    if (!expectedFingerprint.equals(actual)) {
                        throw new CertificateException("Laptop certificate fingerprint changed. Recheck the identity in Workbench before pairing again.");
                    }
                } catch (CertificateException ex) {
                    throw ex;
                } catch (Exception ex) {
                    throw new CertificateException("Could not verify the laptop certificate.", ex);
                }
            }
            @Override public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        };
        SSLContext context = SSLContext.getInstance("TLS");
        context.init(null, new TrustManager[]{pinned}, new SecureRandom());
        return context;
    }

    private HttpsURLConnection openPinnedConnection(URL url, String expectedFingerprint) throws Exception {
        HttpsURLConnection connection = (HttpsURLConnection) url.openConnection();
        connection.setSSLSocketFactory(pinnedSslContext(expectedFingerprint).getSocketFactory());
        // Hostname verification is replaced by an exact SHA-256 certificate pin
        // that the user compared against the laptop's local Workbench display.
        connection.setHostnameVerifier((hostname, session) -> {
            try {
                Certificate[] chain = session.getPeerCertificates();
                return chain.length > 0 &&
                    expectedFingerprint.equals(certificateFingerprint(chain[0].getEncoded()));
            } catch (Exception ex) {
                return false;
            }
        });
        connection.setConnectTimeout(7000);
        connection.setReadTimeout(7000);
        return connection;
    }

    private void pairWithLaptop(String ip, int port, String code, String fingerprint) {
        connectionStatus.setText("Sending the pairing code over the pinned HTTPS connection…");
        network.execute(() -> {
            HttpsURLConnection connection = null;
            try {
                URL url = new URL("https://" + ip + ":" + port + "/api/remote/pair");
                connection = openPinnedConnection(url, fingerprint);
                connection.setRequestMethod("POST");
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json");
                byte[] body = new JSONObject().put("code", code).toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream output = connection.getOutputStream()) {
                    output.write(body);
                }
                int status = connection.getResponseCode();
                String responseBody = readBody(status >= 400 ? connection.getErrorStream() : connection.getInputStream());
                JSONObject response = new JSONObject(responseBody);
                if (status < 200 || status >= 300) {
                    throw new IllegalStateException(response.optString("error", "Laptop pairing was refused."));
                }
                String token = response.getString("token");
                savePairing(ip, port, token, fingerprint);
                runOnUiThread(() -> openLaptop(ip, port, token, fingerprint));
            } catch (Exception ex) {
                runOnUiThread(() -> {
                    connectionStatus.setText("Could not connect: " + ex.getMessage() +
                        "\nCheck the HTTPS port, fingerprint, pairing code and same Wi-Fi network.");
                    connectButton.setEnabled(true);
                });
            } finally {
                if (connection != null) connection.disconnect();
            }
        });
    }

    private String readBody(InputStream input) throws Exception {
        if (input == null) return "{}";
        try (InputStream stream = input; ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int n;
            while ((n = stream.read(buffer)) != -1) output.write(buffer, 0, n);
            return output.toString(StandardCharsets.UTF_8.name());
        }
    }

    private void savePairing(String ip, int port, String token, String fingerprint) throws Exception {
        String encrypted = encrypt(token);
        preferences.edit().putString(IP_KEY, ip).putInt(PORT_KEY, port)
            .putString(TOKEN_KEY, encrypted).putString(FINGERPRINT_KEY, fingerprint).apply();
        activePort = port;
        activeFingerprint = fingerprint;
    }

    private String readToken() {
        try {
            String saved = preferences.getString(TOKEN_KEY, null);
            return saved == null ? null : decrypt(saved);
        } catch (Exception ex) {
            preferences.edit().remove(TOKEN_KEY).remove(FINGERPRINT_KEY).apply();
            return null;
        }
    }

    private String readFingerprint() {
        return preferences.getString(FINGERPRINT_KEY, "");
    }

    private SecretKey getSecretKey() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (store.containsAlias(KEY_ALIAS)) return (SecretKey) store.getKey(KEY_ALIAS, null);
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(
            KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true)
            .build());
        return generator.generateKey();
    }

    private String encrypt(String value) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, getSecretKey());
        byte[] encrypted = cipher.doFinal(value.getBytes(StandardCharsets.UTF_8));
        return Base64.getEncoder().encodeToString(cipher.getIV()) + ":" +
            Base64.getEncoder().encodeToString(encrypted);
    }

    private String decrypt(String value) throws Exception {
        String[] parts = value.split(":", 2);
        if (parts.length != 2) throw new IllegalArgumentException("Invalid saved session.");
        byte[] iv = Base64.getDecoder().decode(parts[0]);
        byte[] encrypted = Base64.getDecoder().decode(parts[1]);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, getSecretKey(), new GCMParameterSpec(128, iv));
        return new String(cipher.doFinal(encrypted), StandardCharsets.UTF_8);
    }

    private void openLaptop(String ip, int port, String token, String fingerprint) {
        activePort = port;
        activeFingerprint = fingerprint;
        String baseUrl = "https://" + ip + ":" + port;
        CookieManager cookies = CookieManager.getInstance();
        cookies.setAcceptCookie(true);
        cookies.removeAllCookies(removed -> cookies.setCookie(
            baseUrl, "goks_session=" + token + "; Path=/; Secure; HttpOnly; SameSite=Strict",
            saved -> {
                cookies.flush();
                runOnUiThread(() -> showWorkspace(ip, port, baseUrl, fingerprint));
            }));
    }

    private void showWorkspace(String ip, int port, String baseUrl, String fingerprint) {
        root = column();
        root.setBackgroundColor(0xFFF4F7F8);

        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setPadding(dp(10), dp(5), dp(10), dp(5));
        top.setBackgroundColor(0xFF102B35);
        TextView label = text("WORKSPACEGOKS", 13, 0xFFFFFFFF);
        label.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        top.addView(label, new LinearLayout.LayoutParams(0, -2, 1));
        Button disconnect = button("Disconnect");
        disconnect.setTextSize(12);
        top.addView(disconnect);
        root.addView(top, params(-1, dp(52)));

        webView = new WebView(this);
        webView.setBackgroundColor(0xFFF4F7F8);
        WebSettings webSettings = webView.getSettings();
        webSettings.setJavaScriptEnabled(true);
        webSettings.setDomStorageEnabled(true);
        webSettings.setLoadsImagesAutomatically(true);
        webSettings.setSupportZoom(false);
        webSettings.setAllowFileAccess(false);
        webSettings.setAllowContentAccess(false);
        webSettings.setAllowFileAccessFromFileURLs(false);
        webSettings.setAllowUniversalAccessFromFileURLs(false);
        webSettings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            webSettings.setSafeBrowsingEnabled(true);
        }
        webView.setWebChromeClient(new WebChromeClient());
        // The WebView only keeps the pinned, paired laptop origin in-app.
        // Expose the phone clipboard there so its Paste/Copy controls work
        // even when Android WebView denies the browser clipboard API.
        webView.addJavascriptInterface(new CompanionClipboardBridge(), "GoksNativeClipboard");
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                boolean sameLaptop = "https".equalsIgnoreCase(uri.getScheme())
                    && ip.equals(uri.getHost()) && uri.getPort() == port;
                if (sameLaptop) return false;
                if ("https".equalsIgnoreCase(uri.getScheme())) {
                    try {
                        startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, uri));
                    } catch (Exception ignored) { }
                }
                return true;
            }

            @Override
            public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
                try {
                    Bundle certificateState = SslCertificate.saveState(error.getCertificate());
                    byte[] encoded = certificateState.getByteArray("x509-certificate");
                    if (encoded != null && fingerprint.equals(certificateFingerprint(encoded))) {
                        handler.proceed();
                    } else {
                        handler.cancel();
                    }
                } catch (Exception ex) {
                    handler.cancel();
                }
            }
        });
        root.addView(webView, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        applySafeAreaInsets(root);
        disconnect.setOnClickListener(v -> disconnectFromLaptop(ip, port, readToken(), fingerprint));
        webView.loadUrl(baseUrl + "/");
    }

    private final class CompanionClipboardBridge {
        private static final int MAX_CLIPBOARD_CHARS = 2 * 1024 * 1024;

        @JavascriptInterface
        public boolean copyText(String value) {
            if (value == null || value.length() > MAX_CLIPBOARD_CHARS) return false;
            try {
                ClipboardManager clipboard = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                if (clipboard == null) return false;
                clipboard.setPrimaryClip(ClipData.newPlainText("WorkspaceGoks", value));
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Copied to clipboard", Toast.LENGTH_SHORT).show());
                return true;
            } catch (Exception ignored) {
                return false;
            }
        }

        @JavascriptInterface
        public boolean shareText(String value) {
            if (value == null || value.trim().isEmpty() || value.length() > MAX_CLIPBOARD_CHARS) return false;
            try {
                Intent send = new Intent(Intent.ACTION_SEND);
                send.setType("text/plain");
                send.putExtra(Intent.EXTRA_TEXT, value);
                Intent chooser = Intent.createChooser(send, "Share from WorkspaceGoks");
                runOnUiThread(() -> {
                    try {
                        startActivity(chooser);
                    } catch (RuntimeException ignored) {
                        Toast.makeText(MainActivity.this, "No share app is available", Toast.LENGTH_SHORT).show();
                    }
                });
                return true;
            } catch (RuntimeException ignored) {
                return false;
            }
        }

        @JavascriptInterface
        public String readText() {
            try {
                ClipboardManager clipboard = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                if (clipboard == null || !clipboard.hasPrimaryClip()) return "";
                ClipData clip = clipboard.getPrimaryClip();
                if (clip == null || clip.getItemCount() == 0) return "";
                CharSequence value = clip.getItemAt(0).coerceToText(MainActivity.this);
                if (value == null) return "";
                return value.length() > MAX_CLIPBOARD_CHARS
                    ? value.subSequence(0, MAX_CLIPBOARD_CHARS).toString()
                    : value.toString();
            } catch (Exception ignored) {
                return "";
            }
        }
    }

    private void disconnectFromLaptop(String ip, int port, String token, String fingerprint) {
        new AlertDialog.Builder(this)
            .setTitle("Disconnect from laptop?")
            .setMessage("This removes the companion's saved session and revokes this phone's pairing on the laptop.")
            .setNegativeButton("Stay connected", null)
            .setPositiveButton("Disconnect", (dialog, which) -> network.execute(() -> {
                try {
                    if (token != null && fingerprint != null && !fingerprint.isEmpty()) {
                        URL url = new URL("https://" + ip + ":" + port + "/api/remote/unpair");
                        HttpsURLConnection connection = openPinnedConnection(url, fingerprint);
                        connection.setRequestMethod("POST");
                        connection.setDoOutput(true);
                        connection.setRequestProperty("Cookie", "goks_session=" + token);
                        connection.setRequestProperty("Content-Type", "application/json");
                        try (OutputStream output = connection.getOutputStream()) {
                            output.write("{}".getBytes(StandardCharsets.UTF_8));
                        }
                        connection.getResponseCode();
                        connection.disconnect();
                    }
                } catch (Exception ignored) { }
                preferences.edit().remove(TOKEN_KEY).remove(IP_KEY).remove(PORT_KEY)
                    .remove(FINGERPRINT_KEY).apply();
                CookieManager.getInstance().removeAllCookies(removed -> runOnUiThread(this::showConnectScreen));
            }))
            .show();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else if (webView != null) {
            showConnectScreen();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        network.shutdownNow();
        super.onDestroy();
    }
}
