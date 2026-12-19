"""
Playwright browser automation renderer for dynamic interactions.
"""

import logging
from typing import Any, Dict, List, Optional
from ingestion.config import PipelineConfig, default_config

logger = logging.getLogger(__name__)


class BrowserRenderer:
    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or default_config
        self._playwright = None
        self._browser = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def start(self) -> bool:
        if self._browser:
            return True
        try:
            from playwright.sync_api import sync_playwright
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=self.config.headless_browser,
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            return True
        except Exception as e:
            logger.warning(f"Failed to start Playwright browser: {e}")
            self._browser = None
            self._playwright = None
            return False

    def close(self) -> None:
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

    @property
    def is_available(self) -> bool:
        return self._browser is not None

    def render_page(self, url: str, wait_selector: Optional[str] = None) -> Optional[str]:
        """Navigates to URL, waits for selector, and returns rendered HTML."""
        if not self._browser and not self.start():
            return None

        context = None
        try:
            context = self._browser.new_context(user_agent=self.config.user_agent)
            page = context.new_page()
            page.goto(url, timeout=self.config.browser_timeout_ms, wait_until="domcontentloaded")
            if wait_selector:
                page.wait_for_selector(wait_selector, timeout=self.config.browser_timeout_ms)
            content = page.content()
            return content
        except Exception as e:
            logger.error(f"Error rendering page {url}: {e}")
            return None
        finally:
            if context:
                try:
                    context.close()
                except Exception:
                    pass

    def interact_with_selector(
        self,
        url: str,
        select_selector: str,
        result_selector: str
    ) -> Dict[str, str]:
        """
        Iterates over all options in select_selector, selects each,
        waits for result_selector to update, and records resulting HTML snippet.
        """
        results: Dict[str, str] = {}
        if not self._browser and not self.start():
            return results

        context = None
        try:
            context = self._browser.new_context(user_agent=self.config.user_agent)
            page = context.new_page()
            page.goto(url, timeout=self.config.browser_timeout_ms, wait_until="domcontentloaded")
            page.wait_for_selector(select_selector, timeout=10000)

            # Get option values
            options = page.eval_on_selector_all(
                f"{select_selector} option",
                "opts => opts.map(o => ({ value: o.value, text: o.innerText }))"
            )

            for opt in options:
                val = opt.get("value")
                text = opt.get("text", "").strip()
                if not val:
                    continue

                try:
                    page.select_option(select_selector, val)
                    page.wait_for_timeout(300)  # Brief delay for DOM mutation
                    snippet = page.inner_html(result_selector)
                    results[text or val] = snippet
                except Exception as inner_e:
                    logger.warning(f"Error selecting option {val}: {inner_e}")
                    results[text or val] = ""

            return results
        except Exception as e:
            logger.error(f"Error during browser interaction on {url}: {e}")
            return results
        finally:
            if context:
                try:
                    context.close()
                except Exception:
                    pass
