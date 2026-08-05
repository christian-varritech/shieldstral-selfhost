const puppeteer = require('puppeteer');

(async () => {
    const browser = await puppeteer.launch({ headless: true });
    const page = await browser.newPage();
    
    await page.setViewport({ width: 1200, height: 1200, deviceScaleFactor: 2 });
    await page.goto('file://' + process.cwd() + '/post.html', { waitUntil: 'networkidle0' });
    
    // Wait for fonts and animations
    await page.waitForTimeout(2000);
    
    await page.screenshot({ path: 'post.png', type: 'png' });
    
    await browser.close();
    console.log('✅ Image rendered: post.png');
})();
