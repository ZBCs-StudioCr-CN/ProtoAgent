"""Exercise the standalone board through the same links as a viewer."""
from collections import deque
from pathlib import Path
from time import monotonic

from .model import Graph, atomic


def _route(links, start, goals):
    """Shortest connector, with ties resolved in the authored page's draw order."""
    previous = {start: None}
    queue = deque([start])
    while queue:
        page = queue.popleft()
        if page in goals:
            path = []
            while page != start:
                path.append(page)
                page = previous[page]
            return path[::-1]
        for target in links[page]:
            if target not in previous:
                previous[target] = page
                queue.append(target)
    raise ValueError(f'No route from {start} to {min(goals)}')


def _walk(g, page, url, cover):
    from playwright.sync_api import TimeoutError

    links = {key: {} for key in g.order}
    for key, widgets in g.layers.items():
        for name, atom in widgets.items():
            if atom.to:
                links[key].setdefault(atom.to, []).append(name)

    pending = set(g.order)
    current = g.model.start
    clicks = 0
    deadline = monotonic() + 90
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('request', lambda req: errors.append('external request ' + req.resource_type)
            if req.url != url and not req.url.startswith(('data:', 'blob:')) else None)
    page.on('websocket', lambda _: errors.append('external WebSocket'))

    def check(step):
        if errors:
            raise ValueError(f'{step}: {errors[0][:300]}')
        if monotonic() > deadline:
            raise ValueError(f'{step}: browser verification exceeded 90s')

    def visit(target, step):
        nonlocal current
        try:
            page.locator(f'[data-screen="{target}"]').wait_for(state='visible')
        except TimeoutError:
            check(step)
            actual = page.locator('[data-screen]').evaluate_all('els => els.map(e => e.dataset.screen)')
            raise ValueError(f'{step}: expected {target}, displayed {actual}') from None
        check(step)
        if target in pending:
            clipped = page.locator('[data-screen] [data-widget]').evaluate_all("""items => items
                .filter(el => el.textContent && !el.matches('input,select') &&
                    (el.scrollWidth > el.clientWidth+1 || el.scrollHeight > el.clientHeight+1))
                .map(el => el.dataset.widget).slice(0,10)""")
            if clipped:
                raise ValueError(f'{target} at {g.model.width}px: clipped text in {clipped}')
            png = page.screenshot(animations='disabled', caret='hide', timeout=10000)
            if target == g.model.start:
                atomic(cover,png)
            atomic(cover.parent/'screenshots'/cover.stem/f'{len(g.order)-len(pending):04}-{target}.png',png)
        pending.discard(target)
        current = target

    def follow(path, flow):
        nonlocal clicks
        for target in path:
            # A card and its caption can both lead to the same destination.
            candidates = links[current][target]
            for widget in reversed(candidates):
                step = f'{flow}: {current}/{widget} -> {target}'
                check(step)
                try:
                    page.locator(f'[data-screen="{current}"] [data-widget="{widget}"]').click(timeout=800)
                    break
                except TimeoutError:
                    check(step)
            else:
                raise ValueError(f'{step}: hidden, missing or blocked link(s) {candidates[:5]}')
            visit(target, step)
            clicks += 1

    page.goto(url, timeout=10000)
    visit(current, 'start')
    size = page.locator('[data-screen]').evaluate('el => [el.offsetWidth, el.offsetHeight]')
    if size != [g.model.width,g.model.height]:
        raise ValueError(f'unexpected layout {size}')
    check('cover')
    for name, path in g.model.flows.items():
        follow(_route(links, current, {path[0]}), name)
        follow(path[1:], name)
    while pending:
        follow(_route(links, current, pending), 'coverage')
    return dict(pages=len(g.order), flows=len(g.model.flows), clicks=clicks)


def verify_presentation(g: Graph, html: Path, cover: Path) -> dict:
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as exc:
        raise ValueError('Install requirements-studio.txt and run python -m playwright install chromium') from exc

    try:
        with sync_playwright() as driver:
            with driver.chromium.launch(timeout=15000) as browser:
                def check(layout, image):
                    viewport = dict(width=layout.model.width, height=layout.model.height)
                    page = browser.new_page(offline=True, viewport=viewport, service_workers='block')
                    page.set_default_timeout(2500)
                    return _walk(layout, page, html.resolve().as_uri(), image)
                report = check(g,cover)
                if g.portrait:
                    report['portrait'] = check(g.portrait,cover.with_name('portrait.png'))
                return report
    except (Error, OSError) as exc:
        raise ValueError(f'Browser verification failed: {exc}') from exc
