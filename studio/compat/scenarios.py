"""Browser acceptance for Studio. Each run starts with a fresh, offline context."""
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright, expect

WIDTHS = [1440, 1280, 768]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def capture(page, folder, name, width):
    page.evaluate('document.fonts.ready')
    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "horizontal overflow")
    page.screenshot(path=folder / f'{name}-{width}.png', full_page=name!='duplicate',
                    animations='disabled', caret='hide')


def viewports(browser, folder, raw, baseline=False):
    bounds = {}
    elements = raw['page']['elements']
    heading = next(n for n in elements.values() if n['type']=='Heading')
    form = next(n for n in elements.values() if n['type']=='CreateLibrary')
    for width in WIDTHS:
        page = browser.new_page(viewport=dict(width=width,height=900), locale='zh-CN', offline=True)
        page.set_default_timeout(5000)
        page.set_default_navigation_timeout(30000)
        page.goto((folder / 'index.html').as_uri())
        expect(page.locator('article')).to_have_count(len(raw['fixtures']))
        for component in raw.get('custom', []):
            instances = [n for n in elements.values() if n['type'] == component['type']]
            rendered = page.locator('[data-component="' + component['type'] + '"]')
            expect(rendered).to_have_count(len(instances))
            for index, instance in enumerate(instances):
                expect(rendered.nth(index).locator('h2')).to_have_text(instance['props'][component['view']['title']])
                expect(rendered.nth(index).locator('p')).to_have_text(instance['props'][component['view']['body']])
        launch = page.locator('[data-launch]')
        expect(launch).to_have_text(heading['props']['button'])
        capture(page, folder, 'normal', width)
        bounds[width] = launch.bounding_box()
        if not baseline:
            page.keyboard.press('Tab')
            expect(page.locator('.reset')).to_be_focused()
            page.keyboard.press('Tab')
            expect(launch).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.locator('#pa-name')).to_be_focused()
            expect(page.locator('.ant-modal-title')).to_have_text(form['props']['title'])
            page.keyboard.press('Escape')
            expect(page.locator('#pa-name')).to_have_count(0)
            expect(launch).to_be_focused()
            search = page.get_by_label('搜索知识库')
            search.fill('暂无此课题')
            expect(page.locator('.empty')).to_be_visible()
            capture(page, folder, 'empty', width)
            page.get_by_text('清除筛选').click()
            expect(page.locator('article')).to_have_count(len(raw['fixtures']))
            launch.click()
            page.locator('#pa-name').fill(raw['fixtures'][0]['name'])
            page.locator('[data-submit]').click()
            expect(page.get_by_role('alert')).to_contain_text('名称已存在')
            capture(page, folder, 'duplicate', width)
        page.close()
    return bounds


def visual_diff(folder, before, after):
    result = {}
    for width in WIDTHS:
        name = f'normal-{width}.png'
        a = Image.open(folder / 'before' / name).convert('RGB')
        b = Image.open(folder / name).convert('RGB')
        require(a.size == b.size, "page dimensions changed")
        pixels = ImageChops.difference(a,b)
        box = pixels.getbbox()
        for rect in (before[width], after[width]):
            x,y = int(rect['x']),int(rect['y'])
            pixels.paste((0,0,0), (x-2,y-2,x+int(rect['width'])+3,y+int(rect['height'])+3))
        require(not pixels.getbbox(), f'unexpected visual change at {width}: {pixels.getbbox()}')
        result[width] = dict(changedBounds=box, outsideButton=0)
    return result


def journeys(browser, folder, raw):
    url = (folder / 'index.html').as_uri()
    page = browser.new_page(locale='zh-CN', offline=True)
    page.set_default_timeout(5000)
    page.set_default_navigation_timeout(30000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.add_init_script("""window.writes=0
      const save=Storage.prototype.setItem
      Storage.prototype.setItem=function(...args){window.writes++;return save.apply(this,args)}
    """)
    page.goto(url)
    rows = page.locator('article')
    total = len(raw['fixtures'])
    expect(rows).to_have_count(total)
    search = page.get_by_label('搜索知识库')
    search.fill('曝光参数')
    expect(rows).to_have_count(1)
    page.get_by_label('收藏摄影与光线',exact=True).click()
    search.fill('')
    page.locator('nav button').filter(has_text='我的收藏').click()
    expect(rows).to_have_count(3)
    page.get_by_label('列表',exact=True).click()
    expect(page.locator('.rows article')).to_have_count(3)
    if raw['project']['template']=='library':
        page.get_by_text('摄影与光线',exact=True).click()
        page.get_by_text('取消收藏',exact=True).click()
        page.keyboard.press('Escape')
    else:
        expect(rows.locator('h2 button')).to_have_count(0)
        page.get_by_label('取消收藏摄影与光线', exact=True).click()
    expect(rows).to_have_count(2)
    writes = lambda: page.evaluate('window.writes')
    start = writes()
    launch = page.locator('[data-launch]')
    name = page.locator('#pa-name')
    submit = page.locator('[data-submit]')
    alert = page.get_by_role('alert')
    launch.click()
    name.fill('取消草稿')
    page.get_by_text('取消',exact=True).click()
    expect(name).to_have_count(0)
    launch.click()
    expect(name).to_have_value('')
    name.fill('   ')
    submit.click()
    expect(alert).to_have_text('请输入知识库名称')
    name.fill('虚拟现实')
    submit.click()
    expect(alert).to_contain_text('名称已存在')
    expect(name).to_have_value('虚拟现实')
    require(writes()==start,'cancel, blank or conflict persisted')
    name.fill('新项目课程库')
    page.get_by_text('问答',exact=True).click()
    submit.evaluate('(el)=>{el.click();el.click()}')
    expect(submit).to_be_disabled()
    expect(rows).to_have_count(total+1)
    expect(rows.first.locator('h2')).to_have_text('新项目课程库')
    expect(rows.first.locator('footer')).to_contain_text('问答')
    saved = page.evaluate("JSON.parse(localStorage.getItem(localStorage.key(0)))")
    require(writes()==start+1 and len(saved)==total+1 and saved[0]['name']=='新项目课程库'
            and saved[0]['id']==rows.first.get_attribute('data-id') and saved[0]['kind']=='问答',
            'expected one write with matching ID, name and kind')
    page.reload()
    expect(rows).to_have_count(total+1)
    search.fill('新项目课程库')
    expect(rows).to_have_count(1)
    expect(rows.first).to_have_attribute('data-id',saved[0]['id'])
    page.once('dialog',lambda dialog:dialog.accept())
    page.locator('.reset').click()
    expect(rows).to_have_count(total)
    for mode, reason in [('timeout','超时'),('denied','权限')]:
        page.goto(url+'#'+mode)
        page.reload()
        expect(rows).to_have_count(total)
        launch.click()
        name.fill('保留草稿')
        submit.click()
        expect(alert).to_contain_text(reason)
        expect(name).to_have_value('保留草稿')
        require(writes()==0, 'failed action persisted')
        if mode=='timeout':
            expect(submit).to_be_enabled()
            submit.click()
            expect(rows).to_have_count(total+1)
            require(writes()==1,'retry must save once')
        else:
            expect(submit).to_be_disabled()
            expect(rows).to_have_count(total)
    page.close()
    require(not errors, str(errors))


def verify(folder:Path, raw, compare=None):
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        try:
            bounds = viewports(browser, folder, raw)
            journeys(browser, folder, raw)
            report = dict(browser=browser.version, widths=WIDTHS, font='Microsoft YaHei, sans-serif',
                          seed=raw['project']['seed'], template=raw['project']['template'],
                          passed=raw['requirements']['cases']+['search','favorite','view','cancel','reset','keyboard'])
            if compare:
                before = viewports(browser, folder / 'before', compare, baseline=True)
                report['visual'] = visual_diff(folder, before, bounds)
            return report
        finally:
            browser.close()
