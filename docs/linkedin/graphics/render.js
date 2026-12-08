// Renders each section of graphics.html to its own PNG.
// Usage: node docs/linkedin/graphics/render.js
const path = require('path');
const { chromium } = require('playwright');

const ids = ['cover', 'post', 'results', 'realchats', 'gate', 'tactics', 'evalloop'];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2000, height: 1200 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, 'graphics.html'));
  await page.evaluate(() => document.fonts.ready);
  for (const id of ids) {
    await page.locator('#' + id).screenshot({ path: path.join(__dirname, `${id}.png`) });
    console.log('wrote', id + '.png');
  }
  await browser.close();
})();
