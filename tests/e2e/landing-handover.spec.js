const { test, expect } = require("./artifact-test");

test.use({ locale: "en-US" });

// Per animation frame: every explanation a reader can see, with the strength of its copy.
async function recordPanels(page) {
  await page.evaluate(() => {
    const frames = window.__handover = [];
    const sample = () => {
      frames.push([...document.querySelectorAll("#story .panel")].flatMap(panel => {
        const style = getComputedStyle(panel);
        const copy = panel.querySelector(".copy");
        const strength = Number(style.opacity) * (copy ? Number(getComputedStyle(copy).opacity) : 1);
        return style.visibility === "hidden" || strength <= 0.05 ? [] : [{ id: panel.id, strength }];
      }));
      requestAnimationFrame(sample);
    };
    requestAnimationFrame(sample);
  });
}

test("slow scrolling hands one explanation over to the next without a cut or an overlap", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  const landing = page.locator("#hg-landing");
  await expect(landing).toHaveClass(/\blive\b/);
  await page.locator("#story").evaluate(story => {
    scrollTo({ top: story.offsetTop + (story.offsetHeight - innerHeight) * 0.2, behavior: "instant" });
  });
  const resting = () => page.evaluate(() => {
    const last = window.__handover?.at(-1) ?? [];
    return last.length === 1 && last[0].strength >= 0.95 ? last[0].id : "";
  });
  await recordPanels(page);
  await expect.poll(resting).toBe("beat-database");
  await page.evaluate(() => { window.__handover.length = 0; });

  await page.mouse.move(700, 450);
  for (let step = 0; step < 60 && await resting() !== "beat-toolchain"; step += 1) {
    await page.mouse.wheel(0, 50);
    await page.waitForTimeout(80);
  }
  await expect.poll(resting).toBe("beat-toolchain");

  const frames = await page.evaluate(() => window.__handover);
  // Never two explanations at once.
  expect(frames.filter(frame => frame.length > 1)).toEqual([]);
  // The change is eased: several frames show the copy between hidden and full strength.
  const partial = frames.filter(frame => frame.length === 1 && frame[0].strength < 0.95).length;
  expect(partial).toBeGreaterThanOrEqual(3);
  await expect(page.locator("#readout")).not.toHaveText("");
});

test("a jump between sections arrives without showing the sections in between", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  await expect(page.locator("#hg-landing")).toHaveClass(/\blive\b/);
  const jump = progress => page.locator("#story").evaluate((story, value) => {
    scrollTo({ top: story.offsetTop + (story.offsetHeight - innerHeight) * value, behavior: "instant" });
  }, progress);
  const resting = () => page.evaluate(() => {
    const last = window.__handover?.at(-1) ?? [];
    return last.length === 1 && last[0].strength >= 0.95 ? last[0].id : "";
  });
  await jump(0.15);
  await recordPanels(page);
  await expect.poll(resting).toBe("beat-database");
  await page.evaluate(() => { window.__handover.length = 0; });
  await jump(0.9);
  await expect.poll(resting).toBe("beat-ai");
  const seen = await page.evaluate(() => [...new Set(window.__handover.flat().map(panel => panel.id))]);
  expect(seen.filter(id => id !== "beat-database" && id !== "beat-ai")).toEqual([]);
  expect((await page.evaluate(() => window.__handover)).filter(frame => frame.length > 1)).toEqual([]);
});
