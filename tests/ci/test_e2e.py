import os
import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        executable = os.environ.get('CHROMIUM_EXECUTABLE')
        options = {'executable_path': executable} if executable else {}
        browser = playwright.chromium.launch(headless=True, **options)
        try:
            yield browser.new_page()
        finally:
            browser.close()


def test_all_garage_forecasts(page, base_url, offline_feed):
    page.goto(base_url + '/parking.html')
    expect(page.locator('#live-status')).to_contain_text('Live feed unavailable')
    expect(page.locator('.parking-card')).to_have_count(4)
    for garage, name in [('north-garage', 'North Garage'), ('west-garage', 'West Garage'), ('south-garage', 'South Garage'), ('south-campus-garage', 'South Campus Garage')]:
        page.locator(f'[data-lot-id="{garage}"]').click()
        expect(page.locator('#forecast-title')).to_have_text(name + ' predicted occupancy' + (' (mock)' if garage != 'north-garage' else ''))
        expect(page.locator('#forecast-body tr')).to_have_count(5)
        expect(page.locator('#forecast-body tr').first).to_contain_text('Monday')
        expect(page.locator('#forecast-body tr').last).to_contain_text('Friday')


def test_refresh_with_offline_feed(page, base_url, offline_feed):
    page.goto(base_url + '/parking.html')
    expect(page.locator('#live-status')).to_contain_text('Live feed unavailable')
    expect(page.locator('#forecast-body tr')).to_have_count(5)
    with page.expect_response(lambda response: response.url.endswith('/api/parking')) as result:
        page.locator('#refresh-btn').click()
    assert result.value.status == 502
    expect(page.locator('#refresh-btn')).to_be_enabled()
    expect(page.locator('.parking-card')).to_have_count(4)
