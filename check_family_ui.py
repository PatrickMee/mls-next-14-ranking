"""Optional headless UI checks. Run against a server serving preview/v1/."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

# For a local export, fulfill just the HTML request and reject all dependencies.
EXPORT = Path(sys.argv[1]) if '://' not in sys.argv[1] else None
URL = 'http://localhost/standalone.html' if EXPORT else sys.argv[1]
SJ = 'san-jose-earthquakes-2014-2026-27'
SVSA = 'svsa-2014-2026-27'
LA = 'la-galaxy-2014-2026-27'


def check_width(page):
    assert page.evaluate('document.body.scrollWidth <= innerWidth'), page.url
    assert all(s not in page.locator('#app').inner_text() for s in ['#null','undefined','NaN'])


def run(browser, width):
    errors = []
    p = browser.new_page(viewport={'width':width,'height':875})
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_default_timeout(3000)
    if EXPORT:
        def offline(route):
            if route.request.url.split('#')[0] == URL:
                route.fulfill(path=EXPORT, content_type='text/html; charset=utf-8')
            else:
                errors.append(route.request.url)
                route.abort()
        p.route('**/*', offline)
    p.goto(URL)
    assert p.locator('.pos').all_inner_texts() == list(map(str,range(1,133)))
    check_width(p)
    if os.environ.get('CAPTURE_DIR'):
        p.screenshot(path=f"{os.environ['CAPTURE_DIR']}/rankings-{width}.png")
    p.check('#show')
    assert p.locator('.pos').all_inner_texts() == ['P']*3+list(map(str,range(1,133)))
    p.uncheck('#show')
    p.fill('#search','San Jose')
    assert p.locator('.pos').all_inner_texts()==['P']
    p.click('a.name')
    p.wait_for_selector('progress')
    assert p.locator('progress').get_attribute('value')=='4'
    assert '4 more games' in p.inner_text('#app') and 'Playing up' in p.inner_text('#app')
    assert p.locator('#plot').count()==0 and '#' not in p.inner_text('.profile')
    check_width(p)
    p.click('.star')
    p.click('.actions a')
    p.select_option('#b',LA)
    p.wait_for_url('**#compare/'+SJ+'/'+LA)
    p.click('summary')
    assert 'Provisional' in p.inner_text('details') and '3–1' in p.inner_text('#app')
    check_width(p)
    p.click('nav [href="#history"]')
    p.wait_for_selector('#switch')
    tables = p.locator('#app table')
    saved = p.get_by_text('Saved updates',exact=True).count()
    assert tables.count() == 1+saved
    for table in tables.all():
        cells = table.locator('tbody tr td:nth-child(2)').all_inner_texts()
        assert cells and all(cell=='Provisional' for cell in cells)
    if EXPORT and EXPORT.name=='index.html' and EXPORT.parent.name=='family':
        assert saved and 'Weekly replay' in p.inner_text('#app')
    check_width(p)
    p.click('nav [href="#rankings"]')
    p.click('#clear')
    p.select_option('#region','Northwest')
    assert p.locator('.pos').count()>5
    p.click('#clear')
    p.click('#options')
    p.check('#more')
    check_width(p)
    p.uncheck('#more')
    p.fill('#search','SVSA')
    p.click('a.name')
    p.wait_for_selector('#plot')
    assert '#11' in p.inner_text('.profile')
    p.click('#back')
    assert '#14' in p.inner_text('#point')
    p.click('#next')
    assert '#11' in p.inner_text('#point')
    check_width(p)
    p.select_option('#event','Fest')
    assert p.locator('.fixture').count()==4
    p.select_option('#switch',LA)
    p.wait_for_url('**#team/'+LA)
    p.select_option('#event','Fest')
    assert p.locator('.fixture').count()==4 and 'San Jose' in p.inner_text('#matches')
    p.select_option('#switch',label='Michigan Wolves')
    p.wait_for_selector('text=Played but excluded')
    assert 'B squad' in p.inner_text('#app') and 'Academy division' in p.inner_text('#app')
    check_width(p)
    p.select_option('#switch',label='PA Classics')
    p.wait_for_selector('summary:has-text("unconfirmed")')
    p.click('summary:has-text("unconfirmed")')
    assert 'No final score' in p.inner_text('#app')
    p.click('nav [href="#team"]')
    p.reload()
    p.wait_for_selector('progress')
    assert 'San Jose' in p.inner_text('h1')
    p.click('nav [href="#method"]')
    p.wait_for_selector('#confidence')
    check_width(p)
    assert not errors, errors
    p.close()
    print(width,'passed',flush=True)


if __name__=='__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
        for width in [390,1360,320,768,1024]:
            run(browser,width)
        browser.close()
