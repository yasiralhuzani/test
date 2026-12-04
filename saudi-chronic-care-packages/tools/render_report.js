// Render an A4 report HTML (CSS paged media: @page margin boxes, named pages) to PDF with Chromium.
// Usage: node tools/render_report.js <report.html> <output.pdf>
// Also prints JSON listing any table, figure or SVG wider than the text column.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [htmlPath, pdfPath] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 665, height: 1000 } });  // 176 mm text column at 96 dpi
  await page.goto('file://' + path.resolve(htmlPath), { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.emulateMedia({ media: 'print' });
  const wide = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('main table, main svg, main figure, main .kpis').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && (r.right > 666 || el.scrollWidth > el.clientWidth + 1))
        out.push({ tag: el.tagName, cls: el.className.baseVal ?? el.className, right: Math.round(r.right), scroll: el.scrollWidth });
    });
    return out;
  });
  console.log(JSON.stringify({ tooWide: wide }));
  await page.pdf({ path: pdfPath, preferCSSPageSize: true, printBackground: true, outline: true, tagged: true });
  await browser.close();
})();
