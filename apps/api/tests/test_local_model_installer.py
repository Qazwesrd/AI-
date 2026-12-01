import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.routers.local_model_installer import (
    StartModelInstallInput,
    model_install_info,
    start_model_install,
    MODEL_NAME,
    MODEL_SIZE_BYTES,
    _ollama_base_url,
)


class LocalModelInstallerTests(unittest.TestCase):
    def test_ollama_base_url_uses_bundled_port_and_validates_it(self):
        import os
        with patch.dict(os.environ, {"AICOMICS_OLLAMA_PORT": "11435"}):
            self.assertEqual(_ollama_base_url(), "http://127.0.0.1:11435")
        with patch.dict(os.environ, {"AICOMICS_OLLAMA_PORT": "invalid"}):
            self.assertEqual(_ollama_base_url(), "http://127.0.0.1:11435")
        with patch.dict(os.environ, {"AICOMICS_OLLAMA_PORT": "70000"}):
            self.assertEqual(_ollama_base_url(), "http://127.0.0.1:11435")

    def test_info_reports_fixed_model_and_no_automatic_download(self):
        with patch("app.routers.local_model_installer._ollama_models", return_value=[]), patch(
            "app.routers.local_model_installer.shutil.disk_usage",
            return_value=type("Usage", (), {"free": 10 * 1024 ** 3})(),
        ):
            result = model_install_info()
        self.assertEqual(result["model"], MODEL_NAME)
        self.assertEqual(MODEL_NAME, "qwen3.5:4b")
        self.assertEqual(MODEL_SIZE_BYTES, 3_324_173_934)
        self.assertTrue(result["enough_space"])
        self.assertFalse(result["automatic_download"])
        self.assertFalse(result["cloud_fallback"])

    def test_download_requires_explicit_consent(self):
        with self.assertRaises(HTTPException) as caught:
            start_model_install(StartModelInstallInput(confirm_download=False))
        self.assertEqual(caught.exception.status_code, 400)

    def test_existing_model_is_not_downloaded_again(self):
        with patch(
            "app.routers.local_model_installer._ollama_models",
            return_value=[{"name": "qwen3.5:4b"}],
        ):
            result = start_model_install(StartModelInstallInput(confirm_download=True))
        self.assertEqual(result["status"], "already_installed")
        self.assertFalse(result["network_used"])
        self.assertFalse(result["cloud_fallback"])


if __name__ == "__main__":
    unittest.main()
