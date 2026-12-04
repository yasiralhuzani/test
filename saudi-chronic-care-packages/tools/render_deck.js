// Render deck_en.html to PDF with Chromium and report any slide whose content overflows.
// Usage: node tools/render_deck.js <deck_en.html> <output.pdf> [screenshot_dir] [pages e.g. 1,5,9]
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [htmlPath, pdfPath, shotDir, pagesArg] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto('file://' + path.resolve(htmlPath), { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  // auto-fit: largest content font size (12–15px) that keeps each slide inside its frame
  const sizes = await page.evaluate(() => {
    const fits = (s) => {
      const c = s.querySelector('.content'), f = s.querySelector('.footer');
      if (!c || !f) return true;
      const fTop = f.getBoundingClientRect().top, sr = s.getBoundingClientRect();
      let mb = 0, mr = 0;
      c.querySelectorAll('*').forEach(el => { const r = el.getBoundingClientRect(); if (r.height > 0) { mb = Math.max(mb, r.bottom); mr = Math.max(mr, r.right); } });
      return mb <= fTop - 8 && mr <= sr.right - 30;
    };
    const out = [];
    document.querySelectorAll('.slide').forEach((s) => {
      const c = s.querySelector('.content');
      if (!c) { out.push(null); return; }
      let best = 12;
      for (let fs = 15; fs >= 12; fs -= 0.25) { c.style.fontSize = fs + 'px'; if (fits(s)) { best = fs; break; } }
      c.style.fontSize = best + 'px';
      out.push(best);
    });
    return out;
  });
  console.log('font sizes:', sizes.join(' '));
  const problems = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('.slide').forEach((s, i) => {
      const c = s.querySelector('.content');
      const f = s.querySelector('.footer');
      if (!c || !f) return;
      const fTop = f.getBoundingClientRect().top;
      let maxBottom = 0, maxRight = 0;
      c.querySelectorAll('*').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.height > 0) { maxBottom = Math.max(maxBottom, r.bottom); maxRight = Math.max(maxRight, r.right); }
      });
      const sRect = s.getBoundingClientRect();
      if (maxBottom > fTop - 2 || maxRight > sRect.right - 30)
        out.push({ slide: i + 1, overBottom: Math.round(maxBottom - fTop), overRight: Math.round(maxRight - (sRect.right - 30)),
                   title: (s.querySelector('h2') || {}).textContent });
    });
    return out;
  });
  console.log(JSON.stringify({ overflow: problems }, null, 1));
  if (shotDir) {
    const want = pagesArg ? pagesArg.split(',').map(Number) : [];
    const slides = await page.$$('.slide');
    for (let i = 0; i < slides.length; i++) {
      if (want.length && !want.includes(i + 1)) continue;
      await slides[i].screenshot({ path: path.join(shotDir, `slide_${String(i + 1).padStart(2, '0')}.png`) });
    }
  }
  await page.pdf({ path: pdfPath, width: '1280px', height: '720px', printBackground: true, preferCSSPageSize: true });
  await browser.close();
})();
