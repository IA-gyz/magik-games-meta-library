import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from session_ui import english_ea_url


class LanguageTests(unittest.TestCase):
    def test_ea_login_and_oauth_redirect_request_english(self):
        for url in [
            "https://www.ea.com/login",
            "https://accounts.ea.com/connect/auth?locale=ar_SA&client_id=client&state=a%2Bb&redirect_uri=https%3A%2F%2Fwww.ea.com%2Flogin#fragment",
        ]:
            result = english_ea_url(url)
            self.assertEqual(parse_qs(urlsplit(result).query)["locale"], ["en_US"])
            if "state=" in url:
                self.assertEqual(parse_qs(urlsplit(result).query)["state"], ["a+b"])
                self.assertEqual(urlsplit(result).fragment, "fragment")
            self.assertEqual(english_ea_url(result), result)

    def test_non_ea_and_non_login_urls_are_untouched(self):
        for url in [
            "https://ea.com.example.org/login?locale=ar_SA",
            "https://store.steampowered.com/login/",
            "https://www.ea.com/games",
            "http://www.ea.com/login",
        ]:
            self.assertEqual(english_ea_url(url), url)


try:
    from PySide6.QtCore import QUrl
    from PySide6.QtWidgets import QApplication, QDialog
    from PySide6.QtWebEngineCore import QWebEnginePage
    import session_ui
except ImportError:
    QWebEnginePage = None


@unittest.skipIf(QWebEnginePage is None, "Qt WebEngine required for the sign-in UI")
class RedirectGuardTests(unittest.TestCase):
    """A locale redirect scheduled just before the dialog closes must not
    touch the page that done() has queued for deletion."""

    @classmethod
    def setUpClass(cls):
        cls.q = QApplication.instance() or QApplication([])

    def test_redirect_scheduled_before_close_is_skipped(self):
        with tempfile.TemporaryDirectory() as root:
            # Skip the initial network load: this test drives the redirect
            # guard directly and must not depend on the outside world.
            with patch.object(
                session_ui.ConnectSession, "load_login", lambda self: None
            ):
                dialog = session_ui.ConnectSession("ea", {"auth_dir": root})
            self.addCleanup(dialog.deleteLater)
            calls = []
            dialog.page.setUrl = lambda url: calls.append(url.toString())
            # Positive control: the login URL is rewritten, the navigation is
            # refused, and the redirect runs through the zero-delay timer.
            self.assertFalse(
                dialog.page.acceptNavigationRequest(
                    QUrl("https://www.ea.com/login"),
                    QWebEnginePage.NavigationType.NavigationTypeLinkClicked,
                    True,
                )
            )
            deadline = time.monotonic() + 3
            while not calls and time.monotonic() < deadline:
                self.q.processEvents()
                time.sleep(0.01)
            self.assertEqual(calls, ["https://www.ea.com/login?locale=en_US"])
            calls.clear()
            # Schedule a second redirect, then close before its timer fires.
            dialog.page.acceptNavigationRequest(
                QUrl("https://www.ea.com/login"),
                QWebEnginePage.NavigationType.NavigationTypeLinkClicked,
                True,
            )
            dialog.done(QDialog.Rejected)
            deadline = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                self.q.processEvents()
                time.sleep(0.01)
            self.assertEqual(calls, [])
            self.q.processEvents()
