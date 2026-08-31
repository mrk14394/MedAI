const { chromium } = require("playwright");

(async () => {
  const baseUrl = process.env.MEDAI_QC_URL || "http://127.0.0.1:8765";
  const screenshotPrefix = process.env.MEDAI_QC_PREFIX || "dashboard/dashboard_qc";
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.waitForSelector("#job-form");
  await page.waitForSelector(".module-card:not(.skeleton)");
  const title = await page.title();
  const jobsText = await page.locator("#jobs").innerText();
  const moduleCount = await page.locator(".module-card").count();
  const readyModuleCount = await page.locator(".module-card.ready").count();
  const jobCount = await page.locator(".job").count();
  if (jobCount) {
    await page.locator(".job").first().click();
    await page.waitForSelector("#result .artifact");
  }
  const artifactCount = await page.locator("#result .artifact").count();
  const dimensions = await page.evaluate(() => ({
    viewport: window.innerWidth,
    body: document.body.scrollWidth,
  }));
  await page.screenshot({ path: `${screenshotPrefix}.png`, fullPage: true });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload({ waitUntil: "networkidle" });
  const mobile = await page.evaluate(() => ({
    viewport: window.innerWidth,
    body: document.body.scrollWidth,
  }));
  await page.screenshot({ path: `${screenshotPrefix}_mobile.png`, fullPage: true });
  await browser.close();

  const result = { title, jobsText, moduleCount, readyModuleCount, artifactCount, dimensions, mobile, consoleErrors: errors };
  console.log(JSON.stringify(result, null, 2));
  if (
    title !== "MedAI Local Review" ||
    moduleCount < 4 ||
    readyModuleCount < 2 ||
    (jobCount > 0 && artifactCount < 1) ||
    dimensions.body > dimensions.viewport ||
    mobile.body > mobile.viewport ||
    errors.length
  ) {
    process.exitCode = 1;
  }
})();
