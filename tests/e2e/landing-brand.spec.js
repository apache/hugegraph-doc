const { test, expect } = require("./artifact-test");

test.use({ locale: "en-US" });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem("hg-language")) localStorage.setItem("hg-language", "en");
    localStorage.setItem("td-color-theme", "light");
  });
});

async function openHome(page, prefix = "") {
  const response = await page.goto(`${prefix}/`);
  expect(response && response.ok()).toBeTruthy();
  await expect(page.locator("#hg-landing")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}

for (const [language, prefix, tagline] of [
  ["en", "", "Full-stack graph platform"],
  ["cn", "/cn", "全栈图技术平台"]
]) {
  for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
    test(`${language} ${viewport.width}x${viewport.height} hero names the product and its tagline in the only h1`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await openHome(page, prefix);
      await expect(page.locator("h1")).toHaveCount(1);
      const heading = page.getByRole("heading", { level: 1 });
      await expect(heading).toHaveCount(1);
      await expect(heading).toHaveText(`Apache HugeGraph ${tagline}`);
      await expect(heading).toHaveAccessibleName(`Apache HugeGraph ${tagline}`);
      await expect(page).toHaveTitle(/Apache HugeGraph/);
      const brand = heading.locator(".hero-brand");
      const line = heading.locator(".hero-tagline");
      await expect(brand).toHaveText("Apache HugeGraph");
      await expect(line).toHaveText(tagline);
      // The entrance animation is on the two lines, not on the h1, so read their own opacity.
      for (const part of [brand, line]) await expect(part).toHaveCSS("opacity", "1");
      const layout = await brand.evaluate(node => {
        const range = document.createRange();
        range.selectNodeContents(node);
        const tops = new Set([...range.getClientRects()].filter(box => box.width > 0).map(box => Math.round(box.top)));
        const box = range.getBoundingClientRect();
        const column = node.closest(".hero-copy").getBoundingClientRect();
        const tagline = node.parentElement.querySelector(".hero-tagline");
        return {
          lines: tops.size,
          left: box.left,
          right: box.right,
          top: box.top,
          bottom: box.bottom,
          columnRight: column.right,
          brandSize: parseFloat(getComputedStyle(node).fontSize),
          taglineSize: parseFloat(getComputedStyle(tagline).fontSize),
          taglineTop: tagline.getBoundingClientRect().top,
          pageWidth: document.documentElement.scrollWidth,
          viewport: innerWidth
        };
      });
      expect(layout.lines).toBe(1);
      expect(layout.left).toBeGreaterThanOrEqual(0);
      expect(layout.right).toBeLessThanOrEqual(layout.columnRight + 1);
      expect(layout.right).toBeLessThanOrEqual(layout.viewport);
      expect(layout.top).toBeGreaterThanOrEqual(0);
      expect(layout.bottom).toBeLessThanOrEqual(viewport.height);
      expect(layout.pageWidth).toBeLessThanOrEqual(layout.viewport);
      expect(layout.brandSize).toBeGreaterThan(layout.taglineSize);
      expect(layout.taglineTop).toBeGreaterThanOrEqual(layout.bottom - layout.brandSize * 0.3);
    });
  }
}

// Records, on animation frames, when the page first scrolls and when the stage reaches each end of the lift-off.
function watchLiftoff(page) {
  return page.evaluate(() => {
    const stage = document.getElementById("stage");
    const canvas = document.getElementById("world");
    const startY = scrollY;
    const seen = { scrolled: null, lit: null, canvas: null, dark: null, between: 0 };
    window.__liftoff = seen;
    const tick = now => {
      const light = Number(getComputedStyle(stage).getPropertyValue("--scene-light"));
      if (seen.scrolled === null && Math.abs(scrollY - startY) > 2) seen.scrolled = now;
      if (seen.scrolled !== null) {
        if (light > 0.02 && light < 0.98) seen.between++;
        if (seen.lit === null && light >= 0.999) seen.lit = now;
        if (seen.dark === null && light <= 0.001) seen.dark = now;
        if (seen.canvas === null && Number(getComputedStyle(canvas).opacity) >= 0.5) seen.canvas = now;
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}

test("a PageDown from the hero plays the stack-to-graph transformation instead of skipping it", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await openHome(page);
  await expect(page.locator("#hg-landing")).toHaveClass(/\blive\b/);
  await page.waitForTimeout(1200);
  await watchLiftoff(page);
  await page.keyboard.press("PageDown");
  await expect.poll(() => page.evaluate(() => window.__liftoff.canvas)).not.toBeNull();
  const down = await page.evaluate(() => window.__liftoff);
  // One key press moves past the whole lift-off; the scene still takes its time to get there.
  expect(down.canvas - down.scrolled).toBeGreaterThanOrEqual(400);
  expect(down.canvas - down.scrolled).toBeLessThan(2500);
  expect(down.lit).toBeLessThanOrEqual(down.canvas);
  expect(down.between).toBeGreaterThanOrEqual(3);
  await expect(page.locator("#world")).toHaveCSS("opacity", "1");
  await expect(page.locator("#beat-database")).toHaveCSS("opacity", "1");

  await page.waitForTimeout(600);
  await watchLiftoff(page);
  await page.keyboard.press("PageUp");
  await expect.poll(() => page.evaluate(() => window.__liftoff.dark)).not.toBeNull();
  const up = await page.evaluate(() => window.__liftoff);
  expect(up.dark - up.scrolled).toBeGreaterThanOrEqual(400);
  expect(up.dark - up.scrolled).toBeLessThan(2500);
  expect(up.between).toBeGreaterThanOrEqual(3);
  await expect(page.locator(".hero-copy")).toBeVisible();
});

test("slow scrolling through the lift-off is not held back", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await openHome(page);
  await expect(page.locator("#hg-landing")).toHaveClass(/\blive\b/);
  await page.mouse.move(700, 450);
  // 40 px every 50 ms is 800 px/s, under the cap: the scene must stay with the scroll position.
  const span = await page.locator("#story").evaluate(story => story.offsetHeight - innerHeight);
  for (let moved = 0; moved < span * 0.1; moved += 40) {
    await page.mouse.wheel(0, 40);
    await page.waitForTimeout(50);
  }
  await page.waitForTimeout(350);
  const state = await page.locator("#story").evaluate(story => {
    const target = -story.getBoundingClientRect().top / (story.offsetHeight - innerHeight);
    const light = Number(getComputedStyle(document.getElementById("stage")).getPropertyValue("--scene-light"));
    return { target, light };
  });
  expect(state.target).toBeGreaterThan(0.095);
  expect(state.light).toBe(1);
});

test("the header keeps its over-hero look only while the animated stage is still the hero", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await openHome(page);
  const landing = page.locator("#hg-landing");
  await expect(landing).toHaveClass(/\blive\b/);
  await expect(landing).toHaveClass(/\bnav-over-hero\b/);
  await page.locator("#story").evaluate(story => {
    scrollTo({ top: story.offsetTop + (story.offsetHeight - innerHeight) * 0.2, behavior: "instant" });
  });
  await expect(landing).not.toHaveClass(/nav-over-hero/);
  await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await expect(landing).toHaveClass(/\bnav-over-hero\b/);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(landing).not.toHaveClass(/\blive\b/);
  await expect(landing).not.toHaveClass(/nav-over-hero/);
});

test("a jump from the hero past the story does not leave the header in its over-hero look", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await openHome(page);
  const landing = page.locator("#hg-landing");
  await expect(landing).toHaveClass(/\bnav-over-hero\b/);
  await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: "instant" }));
  await expect(landing).not.toHaveClass(/nav-over-hero/);
  await page.waitForTimeout(800);
  await expect(landing).not.toHaveClass(/nav-over-hero/);
  await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await expect(landing).toHaveClass(/\bnav-over-hero\b/);
});

test("a jump leaving only the end of the story visible immediately restores header contrast", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await openHome(page);
  await expect(page.locator("#hg-landing")).toHaveClass(/\bnav-over-hero\b/);
  const firstFrame = await page.locator("#story").evaluate(async story => {
    const header = document.querySelector(".td-site-header");
    const headerBottom = header.getBoundingClientRect().bottom;
    scrollBy({ top: story.getBoundingClientRect().bottom - headerBottom / 4, behavior: "instant" });
    await new Promise(requestAnimationFrame);
    return {
      storyBottom: story.getBoundingClientRect().bottom,
      headerBottom,
      overHero: document.querySelector("#hg-landing").classList.contains("nav-over-hero")
    };
  });
  expect(firstFrame.storyBottom).toBeGreaterThan(0);
  expect(firstFrame.storyBottom).toBeLessThan(firstFrame.headerBottom);
  expect(firstFrame.overHero).toBe(false);
});

for (const [language, prefix] of [["en", ""], ["cn", "/cn"]]) {
  test(`${language} late story script leaves a scrolled reader in place and upgrades at the top`, async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.emulateMedia({ reducedMotion: "no-preference" });
    let release;
    const arrived = new Promise(resolve => { release = resolve; });
    // Registered after the fixture route, so it runs first and hands the request back once released.
    await page.route(/\/js\/landing-story[^/]*\.js(\?|$)/, async route => {
      await arrived;
      await route.fallback();
    });
    await page.goto(`${prefix}/`, { waitUntil: "commit" });
    const landing = page.locator("#hg-landing");
    const line = page.locator("#beat-toolchain h2");
    await expect(page.locator("#community-title")).toBeAttached();
    await expect(line).toBeVisible();
    await expect(landing).not.toHaveClass(/\bjs\b/);
    await page.evaluate(() => document.fonts.ready);
    const heroBefore = await page.locator("#hero h1").evaluate(node => node.getBoundingClientRect().top + scrollY);
    await line.evaluate(node => {
      scrollTo({ top: node.getBoundingClientRect().top + scrollY - 200, behavior: "instant" });
    });
    await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(300);
    const top = () => line.evaluate(node => Math.round(node.getBoundingClientRect().top));
    const before = await top();

    release();
    await expect(landing).toHaveClass(/\bjs\b/);
    await page.waitForTimeout(500);
    await expect(landing).not.toHaveClass(/\blive\b/);
    await expect(line).toBeVisible();
    expect(Math.abs(await top() - before)).toBeLessThanOrEqual(2);
    // The held page keeps the hero where the plain page had it.
    const heroHeld = await page.locator("#hero h1").evaluate(node => node.getBoundingClientRect().top + scrollY);
    expect(Math.abs(heroHeld - heroBefore)).toBeLessThanOrEqual(2);
    // All four explanations stay in the document while the story is held.
    for (const beat of ["database", "toolchain", "computing", "ai"]) {
      await expect(page.locator(`#beat-${beat}`)).toBeVisible();
    }

    // Scrolling within the page does not start the story under the reader.
    await page.mouse.move(700, 450);
    await page.mouse.wheel(0, 300);
    await page.waitForTimeout(300);
    await expect(landing).not.toHaveClass(/\blive\b/);

    await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await expect(landing).toHaveClass(/\blive\b/);
    await expect.poll(() => page.evaluate(() => scrollY)).toBeLessThan(2);
    const heading = page.locator("#hero h1");
    await expect(heading).toBeVisible();
    const heroAfter = await heading.evaluate(node => node.getBoundingClientRect().top + scrollY);
    // The plain hero and the animated hero put the heading in the same place.
    expect(Math.abs(heroAfter - heroBefore)).toBeLessThanOrEqual(2);
    await expect(page.locator("#world")).toBeAttached();
  });
}

test("a late story script still leaves reduced-motion readers on the static page at the top", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  let release;
  const arrived = new Promise(resolve => { release = resolve; });
  await page.route(/\/js\/landing-story[^/]*\.js(\?|$)/, async route => {
    await arrived;
    await route.fallback();
  });
  await page.goto("/", { waitUntil: "commit" });
  const landing = page.locator("#hg-landing");
  await expect(page.locator("#community-title")).toBeAttached();
  await page.locator("#beat-toolchain h2").evaluate(node => {
    scrollTo({ top: node.getBoundingClientRect().top + scrollY - 200, behavior: "instant" });
  });
  release();
  await expect(landing).toHaveClass(/\bjs\b/);
  await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await page.waitForTimeout(400);
  await expect(landing).not.toHaveClass(/\blive\b/);
  for (const beat of ["database", "toolchain", "computing", "ai"]) {
    await expect(page.locator(`#beat-${beat}`)).toBeVisible();
  }
});

for (const motion of ["no-preference", "reduce"]) {
  test(`a late story script keeps a stack narrower than 712 px in place (${motion})`, async ({ page }) => {
    await page.setViewportSize({ width: 1200, height: 900 });
    await page.emulateMedia({ reducedMotion: motion });
    let release;
    const arrived = new Promise(resolve => { release = resolve; });
    await page.route(/\/js\/landing-story[^/]*\.js(\?|$)/, async route => {
      await arrived;
      await route.fallback();
    });
    await page.goto("/", { waitUntil: "commit" });
    const landing = page.locator("#hg-landing");
    await expect(page.locator("#community-title")).toBeAttached();
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => scrollTo({ top: 400, behavior: "instant" }));
    const box = () => page.locator("#hg-stack .hgs-scene").evaluate(node => {
      const r = node.getBoundingClientRect();
      const columns = getComputedStyle(document.querySelector("#hg-stack .hgs-labels")).gridTemplateColumns.split(" ").length;
      return { left: r.left, top: r.top + scrollY, width: r.width, columns };
    });
    const before = await box();
    release();
    await expect(landing).toHaveClass(/\bjs\b/);
    await page.waitForTimeout(300);
    const after = await box();
    expect(after.columns).toBe(before.columns);
    for (const key of ["left", "top", "width"]) expect(Math.abs(after[key] - before[key])).toBeLessThanOrEqual(2);
  });
}

test("the static legend follows a resize", async ({ page }) => {
  await page.setViewportSize({ width: 1200, height: 900 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const stack = page.locator("#hg-stack");
  await expect(stack).toHaveAttribute("data-labels", "none");
  await page.setViewportSize({ width: 1600, height: 900 });
  await expect(stack).toHaveAttribute("data-labels", "side");
  await page.setViewportSize({ width: 900, height: 900 });
  await expect(stack).toHaveAttribute("data-labels", "none");
});
