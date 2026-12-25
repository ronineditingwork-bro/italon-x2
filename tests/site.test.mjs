// Проверки собранного сайта (scripts/build-site.mjs): страницы на месте, пути относительные,
// внутренние ссылки и ресурсы ведут на существующие файлы, на главной не грузится каталог.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, stat } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
process.env.SITE_BUILD_QUIET = '1';
const { pages } = await import('../scripts/build-site.mjs');
const pub = resolve(import.meta.dirname, '../public');
const fileFor = path => resolve(pub, path.endsWith('/') ? `.${path}index.html` : `.${path}`);
const exists = async file => { try { return (await stat(file)).isFile(); } catch { return false; } };

test('все страницы собраны: главная, разделы, 75 коллекций, 1202 товара, 404', async () => {
  const paths = new Set(pages.map(p => p.path));
  for (const path of ['/', '/collections/', '/x2/', '/catalog/', '/calculator/', '/inspiration/', '/salon/', '/404.html']) assert.ok(paths.has(path), path);
  assert.equal(pages.filter(p => /^\/collections\/[^/]+\/$/.test(p.path)).length, 75);
  assert.equal(pages.filter(p => p.path.startsWith('/product/')).length, 1202);
  const catalog = JSON.parse(await readFile(resolve(pub, 'data/catalog.json'), 'utf8'));
  assert.equal(catalog.products.length, 1202);
});

test('пути относительные, ссылки и ресурсы существуют (выборка страниц)', async () => {
  const sample = pages.filter((p, i) => !p.path.startsWith('/product/') || i % 97 === 0);
  for (const page of sample) {
    if (page.is404) continue;
    const file = fileFor(page.path);
    const html = await readFile(file, 'utf8');
    assert.doesNotMatch(html, /(?:href|src)="\/(?!\/)/, `${page.path}: абсолютный путь от корня домена`);
    for (const [, ref] of html.matchAll(/(?:href|src)="([^"#]+)"/g)) {
      if (/^(https?:|mailto:|tel:|data:)/.test(ref)) continue;
      const clean = decodeURIComponent(ref.split('?')[0]);
      const target = resolve(dirname(file), clean.endsWith('/') || clean === '' ? `${clean}index.html` : clean);
      assert.ok(await exists(target), `${page.path}: нет файла для ${ref}`);
    }
  }
});

test('главная не загружает каталог и показывает данные без JS', async () => {
  const html = await readFile(resolve(pub, 'index.html'), 'utf8');
  assert.doesNotMatch(html, /catalog\.json/);
  assert.match(html, /Пространство, в котором хочется быть/);
  assert.match(html, /Бабушкина, 248/);
  assert.match(html, /\+7 918 24 89 248/);
  assert.doesNotMatch(html, /<html[^>]*class="(?:[^"]* )?js[ "]/); // скрытие до анимации — только классом, который ставит скрипт
});

test('sitemap.xml: только публичные индексируемые страницы, адреса абсолютные и без повторов', async () => {
  const xml = await readFile(resolve(pub, 'sitemap.xml'), 'utf8');
  assert.match(xml, /^<\?xml version="1\.0" encoding="UTF-8"\?>\n<urlset xmlns="http:\/\/www\.sitemaps\.org\/schemas\/sitemap\/0\.9">/);
  const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]);
  assert.equal(new Set(urls).size, urls.length, 'повторы адресов');
  const expected = pages.filter(p => !p.is404 && !p.noindex).map(p => 'https://italon-x2.ru' + p.path).sort();
  assert.deepEqual(urls, expected);
  assert.equal(urls.length, 1289);       // + /outdoor/, /privacy/ и /pool/
  for (const url of urls) {
    assert.match(url, /^https:\/\/italon-x2\.ru\/([a-z0-9-]+\/)*$/, url);
    assert.doesNotMatch(url, /\/404\.html|\/api\/|\?|yandex_|\.json/, url);
  }
  assert.ok(urls.includes('https://italon-x2.ru/') && urls.includes('https://italon-x2.ru/product/610010004077/'));
  const robots = await readFile(resolve(pub, 'robots.txt'), 'utf8');
  assert.match(robots, /^User-agent: \*\nDisallow: \/api\/\n\nSitemap: https:\/\/italon-x2\.ru\/sitemap\.xml\n$/);
});

test('индексация: страницы открыты, 404 закрыта', async () => {
  const noindex = /<meta name="robots" content="noindex/;
  assert.doesNotMatch(await readFile(fileFor('/'), 'utf8'), noindex);
  assert.doesNotMatch(await readFile(fileFor('/product/610010004077/'), 'utf8'), noindex);
  assert.match(await readFile(fileFor('/404.html'), 'utf8'), noindex);
});

test('редакционные эффекты подключены с прогрессивным улучшением, без React', async () => {
  const home = await readFile(fileFor('/'), 'utf8');
  assert.match(home, /data-motion-parallax/);
  assert.match(home, /data-motion-magnet/);
  assert.match(home, /data-motion-spotlight/);
  const css = await readFile(resolve(pub, 'assets/site.css'), 'utf8');
  assert.match(css, /motion-enhanced/);
  assert.match(css, /lenis/);
  const pkg = JSON.parse(await readFile(resolve(import.meta.dirname, '../package.json'), 'utf8'));
  assert.equal(pkg.dependencies.gsap, '3.15.0');
  assert.equal(pkg.dependencies.lenis, '1.3.27');
  assert.ok(!pkg.dependencies.react, 'React runtime must not be added to this site');
});

test('слой движения: хуки на четырёх страницах, панель сравнения только в тестовой сборке', async () => {
  for (const [path, attr] of [['/x2/', 'data-motion-spotlight'], ['/x2/', 'data-motion-magnet'], ['/inspiration/', 'data-motion-spotlight'], ['/inspiration/', 'data-motion-magnet'], ['/collections/', 'data-motion-spotlight']]) {
    assert.match(await readFile(fileFor(path), 'utf8'), new RegExp(attr), `${path}: ${attr}`);
  }
  const home = await readFile(fileFor('/'), 'utf8');
  if (process.env.SITE_PREVIEW !== '1') assert.doesNotMatch(home, /data-preview/, 'панель сравнения не должна попадать в рабочую сборку');
  for (const path of ['/catalog/', '/lab/', '/outdoor/', '/product/610010004077/']) assert.doesNotMatch(await readFile(fileFor(path), 'utf8'), /data-motion-/, `${path} не должна получать эффекты`);
});

test('рекомендуемый клей: блок в карточке плитки с правилом, нет блока без правила; место под блок в корзине на каждой странице', async () => {
  const catalog = JSON.parse(await readFile(resolve(pub, 'data/catalog.json'), 'utf8'));
  const code = (section, format) => catalog.products.find(p => p.section === section && p.format === format).code;
  const tile = await readFile(fileFor(`/product/${code('italon', '60X120')}/`), 'utf8');
  assert.match(tile, /id="adhesive-title">Рекомендуемый клей</);
  assert.match(tile, /Внутри помещений: пол и стены/); assert.match(tile, /<b>Keraflex Extra S1<\/b>/); assert.match(tile, /adhesive__class">C2TE&nbsp;S1</);
  assert.match(tile, /На улице: пол<\/dt><dd>Ultralite S2 \(C2E&nbsp;S2\), Kerabond T-R \+ Isolastic \(C2E&nbsp;S2\) или Ultraflex S2 \(C2TE&nbsp;S2\)/);
  assert.match(tile, /Keralastic T \(R2T\)/); assert.doesNotMatch(tile, /Ultrabond|Ultralite S1|Granirapid/); assert.match(tile, /Primer G/);
  const x2 = await readFile(fileFor(`/product/${code('x2', '60X60')}/`), 'utf8');
  assert.match(x2, /На улице: пол<\/h3>/); assert.match(x2, /толщиной 20&nbsp;мм при укладке на клей/); assert.doesNotMatch(x2, /Быстрый ввод/);   // быстрых клеев в прайсе нет
  for (const [section, format] of [['italon', '120X120'], ['italon', '120X278'], ['x2', '60X120'], ['coliseum', '60X60']])
    assert.doesNotMatch(await readFile(fileFor(`/product/${code(section, format)}/`), 'utf8'), /adhesive-title/, `${section} ${format}: правила нет — блока быть не должно`);
  for (const path of ['/', '/catalog/', '/salon/']) assert.match(await readFile(fileFor(path), 'utf8'), /id="cart-mapei" aria-live="polite" hidden/, path);   // затирка и клей Mapei — после создания КП
});

test('cookie: уведомление со ссылкой на условия есть на страницах; в политике — раздел о cookie сайта', async () => {
  const { readFile } = await import('node:fs/promises');
  for (const f of ['public/index.html', 'public/catalog/index.html', 'public/x2/game/index.html']) {
    const html = await readFile(f, 'utf8');
    assert.match(html, /data-cookie-note[^>]*hidden/, f); assert.match(html, /href="[^"]*privacy\/#cookie"/, f); assert.match(html, /data-cookie-ok/, f);
  }
  const pp = await readFile('public/privacy/index.html', 'utf8');
  assert.match(pp, /id="cookie"/); assert.match(pp, /__Host-italon_cart/); assert.doesNotMatch(pp, /не использует cookie и не подключает/);
});

test('SEO: канонический адрес, Open Graph и микроразметка Schema.org на страницах; у 404 — нет', async () => {
  const { readFile } = await import('node:fs/promises');
  const ld = html => [...html.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/g)].map(m => JSON.parse(m[1]));
  const page = async f => readFile(f, 'utf8');
  for (const [f, url] of [['public/index.html', '/'], ['public/salon/index.html', '/salon/'], ['public/product/610010001539/index.html', '/product/610010001539/']]) {
    const html = await page(f);
    assert.match(html, new RegExp(`<link rel="canonical" href="https://italon-x2\\.ru${url}">`), f);
    assert.match(html, /<meta property="og:image" content="https:\/\/italon-x2\.ru\/media\/[^"]+">/, f);
    assert.match(html, /<meta property="og:title" content="[^"]+">/, f);
  }
  const salon = ld(await page('public/salon/index.html'))[0];
  assert.equal(salon['@type'], 'HomeGoodsStore'); assert.equal(salon.telephone, '+79182489248'); assert.equal(salon.address.streetAddress, 'ул. Бабушкина, 248');
  const product = ld(await page('public/product/610010001539/index.html'))[0];
  assert.equal(product['@type'], 'Product'); assert.equal(product.sku, '610010001539'); assert.equal(product.offers.priceCurrency, 'RUB'); assert.match(product.offers.price, /^\d+\.\d\d$/);
  assert.match(await page('public/collections/x2-aura/index.html'), /itemtype="https:\/\/schema\.org\/BreadcrumbList"/);
  assert.doesNotMatch(await page('public/404.html'), /rel="canonical"|ld\+json/);
});

test('новогодний слой включается только с 15 декабря по 14 января', async () => {
  const { inSeason, countdown } = await import('../site/js/winter.mjs');
  for (const [m, d, on] of [[11, 14, false], [11, 15, true], [11, 31, true], [0, 1, true], [0, 14, true], [0, 15, false], [6, 1, false]]) assert.equal(inSeason(new Date(2027, m, d)), on, `${d}.${m + 1}`);
  assert.deepEqual(countdown(new Date(2026, 11, 25, 18, 29, 30)), { year: 2027, done: false, parts: [6, 5, 30, 30] });
  assert.deepEqual(countdown(new Date(2026, 11, 31, 23, 59, 59)).parts, [0, 0, 0, 1]);
  assert.deepEqual(countdown(new Date(2027, 0, 1)), { year: 2027, done: true });
  assert.equal(countdown(new Date(2027, 11, 15)).year, 2028);
});
