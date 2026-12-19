"""
Test 3: Dynamic page state changing after a programme selection.
"""

from unittest.mock import MagicMock, patch
from ingestion.browser_renderer import BrowserRenderer


def test_dynamic_programme_selector_state_change():
    """
    Tests that selecting different programme options causes dynamic state changes
    and extracts the updated DOM snippets correctly.
    """
    renderer = BrowserRenderer()

    # Mock the browser context and page evaluation
    mock_page = MagicMock()
    mock_context = MagicMock()
    mock_context.new_page.return_value = mock_page

    # Simulate options in select
    mock_page.eval_on_selector_all.return_value = [
        {"value": "cse", "text": "BTech CSE"},
        {"value": "mca", "text": "MCA"},
    ]

    # Simulate dynamic inner HTML changing on selection
    def fake_inner_html(selector):
        if mock_page.select_option.call_args[0][1] == "cse":
            return "<div class='fee'>2,62,000</div>"
        return "<div class='fee'>1,52,400</div>"

    mock_page.inner_html.side_effect = fake_inner_html

    renderer._browser = MagicMock()
    renderer._browser.new_context.return_value = mock_context

    results = renderer.interact_with_selector("http://example.com/fee", "#ddlstproduct", ".fee-panel")

    assert "BTech CSE" in results
    assert "2,62,000" in results["BTech CSE"]
    assert "MCA" in results
    assert "1,52,400" in results["MCA"]
