import unittest

import command_security


class CommandEnvironmentSecurityTests(unittest.TestCase):
    def test_removes_common_api_tokens_and_credentials(self):
        source = {
            "PATH": "/usr/bin",
            "OPENAI_API_KEY": "openai-secret",
            "GITHUB_TOKEN": "github-secret",
            "AZURE_CLIENT_SECRET": "azure-secret",
            "DATABASE_PASSWORD": "db-secret",
            "GOOGLE_APPLICATION_CREDENTIALS": "/secrets/google.json",
        }
        clean, count = command_security.sanitized_environment(source)
        self.assertEqual(clean, {"PATH": "/usr/bin"})
        self.assertEqual(count, 5)

    def test_preserves_normal_development_environment(self):
        source = {
            "PATH": "/usr/bin",
            "SYSTEMROOT": "C:\\Windows",
            "TEMP": "C:\\Temp",
            "NODE_ENV": "development",
            "WORKSPACE": "C:\\Projects\\WorkspaceGoks",
            "GOKS_SUBAGENT_NUM_CTX": "4096",
        }
        clean, count = command_security.sanitized_environment(source)
        self.assertEqual(clean, source)
        self.assertEqual(count, 0)

    def test_secret_matching_is_case_insensitive_and_catches_provider_suffixes(self):
        source = {
            "deepseek_api_key": "key",
            "my_service_refresh_token": "token",
            "service_password": "password",
            "PUBLIC_API_URL": "https://api.example.com",
        }
        clean, count = command_security.sanitized_environment(source)
        self.assertEqual(clean, {"PUBLIC_API_URL": "https://api.example.com"})
        self.assertEqual(count, 3)


if __name__ == "__main__":
    unittest.main()
