const { test, expect } = require("./artifact-test");

const AI_ORIGIN = "http://127.0.0.1:4174";
const mockBundle = `
(function () {
  var queued = window.Kapa && window.Kapa.q ? window.Kapa.q.slice() : [];
  window.__kapaCalls = window.__kapaCalls || [];
  window.Kapa = function (method, value) {
    window.__kapaCalls.push([method, value]);
    if (method === 'render' && value && value.onRender) value.onRender();
  };
  queued.forEach(function (args) { window.Kapa.apply(null, Array.from(args)); });
})();`;

test.beforeEach(async ({}, testInfo) => {
  testInfo.skip(!process.env.AI_SITE_ROOT, "AI-enabled fixture was not built");
});

for (const [locale, route, source, language] of [
  ["en", "/docs/", "e2e-source-en", "en"],
  ["cn", "/cn/docs/", "e2e-source-cn", "zh"]
]) {
  test(`AI tail is click-gated and locale-bound for ${locale}`, async ({ page }) => {
    const requests = [];
    await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
      requests.push(route.request().url());
      await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
    });
    await page.goto(AI_ORIGIN + route);
    expect(requests).toEqual([]);
    await page.evaluate(() =>
      document.documentElement.setAttribute("data-bs-theme", "dark")
    );
    const launcher = page.locator(".hg-ask-ai-launcher");
    await expect(launcher).toBeVisible();
    await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();

    await page.locator("[data-td-shell-search-open]").first().click();
    const input = page.locator("#td-shell-search .td-shell-search__input");
    await input.fill("  server auth  ");
    const tail = page.getByRole("option").filter({ hasText: /Ask AI|询问 AI|问 AI/ });
    await expect(tail).toBeVisible();
    await expect(tail).toContainText("server auth");
    await input.fill("");
    await expect(tail).toHaveCount(0);
    await input.fill(">theme");
    await expect(tail).toHaveCount(0);
    await input.fill("server auth");
    await tail.click();
    await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
    expect(requests).toEqual([]);
    await page.locator("[data-hg-ai-consent] [data-hg-ai-continue]").click();
    await expect.poll(() => requests.length).toBe(1);
    await expect.poll(() => page.evaluate(() => window.__kapaCalls || [])).toContainEqual([
      "setSourceGroupIDs", [source]
    ]);
    const script = page.locator("script[data-hg-kapa-widget]");
    await expect(script).toHaveAttribute("data-language", language);
    const config = await page.locator("#hg-ai-config").evaluate(node => JSON.parse(node.textContent));
    expect(config.version).toBe("latest");
    expect(config.labels.version).toContain("latest");
    expect(config.exampleQuestions).toHaveLength(36);
    const displayed = (await script.getAttribute("data-example-questions")).split(",");
    expect(displayed).toHaveLength(3);
    expect(new Set(displayed).size).toBe(3);
    expect(displayed.every(question => config.exampleQuestions.includes(question))).toBe(true);
    await expect(script).not.toHaveAttribute("data-chat-disclaimer");
    await expect(script).toHaveAttribute("data-answer-cta-button-enabled", "true");
    await expect(script).toHaveAttribute("data-answer-cta-button-text", config.labels.community);
    await expect(script).toHaveAttribute("data-answer-cta-button-link", "https://github.com/apache/hugegraph/issues");
    expect(await script.evaluate(node => Array.from(node.attributes).some(attr =>
      /handoff|email/.test(attr.name)))).toBe(false);
    await expect(script).toHaveAttribute("data-user-analytics-cookie-enabled", "false");
    await expect(script).toHaveAttribute("data-user-analytics-fingerprint-enabled", "false");
    await expect(script).toHaveAttribute("data-source-group-ids-include", source);
    await expect(script).toHaveAttribute("data-project-color", "#532fc9");
    await expect(script).toHaveAttribute("data-project-color-dark", "#a693e3");
    await expect(script).toHaveAttribute("data-anchor-color-dark", "#baace9");
    await expect(script).toHaveAttribute(
      "data-color-scheme-selector", "[data-bs-theme='dark']"
    );
    const calls = await page.evaluate(() => window.__kapaCalls);
    expect(calls).toContainEqual([
      "open", { mode: "ai", query: "server auth", submit: true }
    ]);
  });
}

test("AI consent cancel and Escape keep native search local", async ({ page }) => {
  const requests = [];
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  const launcher = page.locator(".hg-ask-ai-launcher");
  const consent = page.locator("[data-hg-ai-consent]");
  await expect(consent).toBeHidden();
  await launcher.click();
  await expect(consent).toBeVisible();
  await consent.locator("[data-hg-ai-cancel]").click();
  await expect(consent).toBeHidden();
  await expect(launcher).toBeFocused();
  expect(requests).toEqual([]);
  await launcher.click();
  await expect(consent).toBeVisible();
  await consent.press("Escape");
  await expect(consent).toBeHidden();
  await expect(launcher).toBeFocused();
  expect(requests).toEqual([]);
  await page.locator("[data-td-shell-search-open]").first().click();
  await expect(page.locator("#td-shell-search .td-shell-search__input")).toBeVisible();
});

test("AI 500 remains non-blocking and retry issues one fresh request", async ({ page }) => {
  let attempts = 0;
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
    attempts += 1;
    if (attempts === 1) await route.fulfill({ status: 500, body: "failed" });
    else await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  const launcher = page.locator(".hg-ask-ai-launcher");
  await launcher.click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  expect(attempts).toBe(0);
  await page.locator("[data-hg-ai-consent] [data-hg-ai-continue]").click();
  await expect.poll(() => attempts).toBe(1);
  await expect(launcher).toHaveAttribute("data-hg-ai-state", "error");
  await expect(launcher).toHaveAttribute("title", /unavailable/i);
  await expect(launcher).toBeFocused();
  await launcher.click();
  await expect.poll(() => attempts).toBe(2);
  await expect(launcher).toHaveAttribute("data-hg-ai-state", "ready");
  await expect(launcher).not.toHaveAttribute("title", /unavailable/i);
});

test("AI pending timeout discards stale state and retry waits for a fresh bundle", async ({
  page
}) => {
  let attempts = 0;
  let releaseStale;
  const staleGate = new Promise((resolve) => { releaseStale = resolve; });
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
    attempts += 1;
    if (attempts === 1) {
      await staleGate;
    }
    await route.fulfill({
      status: 200,
      contentType: "text/javascript",
      body: mockBundle
    });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  const launcher = page.locator(".hg-ask-ai-launcher");
  await launcher.click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  expect(attempts).toBe(0);
  await page.locator("[data-hg-ai-consent] [data-hg-ai-continue]").click();
  await expect.poll(() => attempts).toBe(1);
  await expect(launcher).toHaveAttribute("data-hg-ai-state", "error", {
    timeout: 7_000
  });
  await launcher.click();
  await expect.poll(() => attempts).toBe(2);
  await expect(launcher).toHaveAttribute("data-hg-ai-state", "ready");
  expect(
    await page.locator("script[data-hg-kapa-widget]").getAttribute("src")
  ).toContain("?hg-retry=2");
  expect(
    await page.evaluate(() =>
      (window.__kapaCalls || []).filter(([method]) => method === "open").length
    )
  ).toBe(1);

  releaseStale();
  await page.waitForTimeout(250);
  expect(
    await page.evaluate(() =>
      (window.__kapaCalls || []).filter(([method]) => method === "open").length
    )
  ).toBe(1);
});


test("native AI row supports keyboard selection, IME, and consent focus handoff", async ({ page }) => {
  const requests = [];
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  await page.locator("[data-hg-ai-cancel]").click();
  await page.locator("[data-td-shell-search-open]").first().click();
  const input = page.locator("#td-shell-search .td-shell-search__input");
  await input.fill("server");
  const tail = page.getByRole("option").filter({ hasText: "Ask AI:" });
  await expect(tail).toBeVisible();
  await input.press("Control+End");
  await expect(tail).toHaveAttribute("aria-selected", "true");
  await input.dispatchEvent("keydown", { key: "Enter", isComposing: true });
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await input.press("Enter");
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  await expect(page.locator("#td-shell-search")).toBeHidden();
  await page.locator("[data-hg-ai-cancel]").click();
  await expect(page.locator(".hg-ask-ai-launcher")).toBeFocused();
  expect(requests).toEqual([]);

  await page.locator("[data-td-shell-search-open]").first().click();
  await input.fill("zzzxqnonexistentzzzxq");
  await expect(tail).toBeVisible();
  await expect(tail).toHaveAttribute("aria-selected", "true");
  await input.press("Enter");
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => page.evaluate(() => window.__kapaCalls || [])).toContainEqual([
    "open", { mode: "ai", query: "zzzxqnonexistentzzzxq", submit: true }
  ]);
});

test("reopening native search cancels a pending AI handoff", async ({ page }) => {
  let release;
  const gate = new Promise((resolve) => { release = resolve; });
  let requested = false;
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async (route) => {
    requested = true;
    await gate;
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await page.locator("[data-td-shell-search-open]").first().click();
  const input = page.locator("#td-shell-search .td-shell-search__input");
  await input.fill("zzzxqnonexistentzzzxq");
  await expect(page.getByRole("option").filter({ hasText: "Ask AI:" })).toBeVisible();
  await input.press("Enter");
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requested).toBe(true);
  await page.locator("[data-td-shell-search-open]").first().click();
  await expect(input).toBeFocused();
  release();
  await expect(page.locator(".hg-ask-ai-launcher")).toHaveAttribute("data-hg-ai-state", "idle");
  await page.waitForTimeout(250);
  expect(await page.evaluate(() => (window.__kapaCalls || []).filter(([method]) => method === "open"))).toEqual([]);
  await expect(input).toBeFocused();
});


test("persistent consent survives language navigation, reload and a fresh tab without loading AI", async ({ page }) => {
  const requests = [];
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
  await expect(page.locator(".hg-ask-ai-launcher")).toBeVisible();
  await page.locator(".hg-ask-ai-launcher").click();
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requests.length).toBe(1);

  await page.goto(AI_ORIGIN + "/cn/docs/");
  expect(requests).toHaveLength(1);
  await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await expect.poll(() => requests.length).toBe(2);
  await expect(page.locator("script[data-hg-kapa-widget]")).toHaveAttribute("data-language", "zh");

  await page.reload();
  await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  expect(requests).toHaveLength(2);
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await expect.poll(() => requests.length).toBe(3);
  const fresh = await page.context().newPage();
  await fresh.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await fresh.goto(AI_ORIGIN + "/docs/");
  await expect(fresh.locator("[data-hg-ai-consent]")).toBeHidden();
  await expect(fresh.locator(".hg-ask-ai-launcher")).toBeVisible();
  await expect(fresh.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  expect(requests).toHaveLength(3);
  await fresh.close();
});

test("blocked local storage requires fresh consent after navigation", async ({ page }) => {
  const requests = [];
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", {
      get() { throw new DOMException("Storage disabled", "SecurityError"); },
    });
  });
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  await page.locator("[data-hg-ai-cancel]").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await page.reload();
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  expect(requests).toHaveLength(0);
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requests.length).toBe(1);
  await page.goto(AI_ORIGIN + "/cn/docs/");
  await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  expect(requests).toHaveLength(1);
});


test("explicit Ask AI activation shows a nonmodal disclosure before agreement", async ({ page }) => {
  const requests = [];
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  const notice = page.locator("[data-hg-ai-consent]");
  await expect(notice).toBeHidden();
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(notice).toBeVisible();
  expect(await notice.evaluate(node => node.tagName)).toBe("SECTION");
  await expect(notice).not.toHaveAttribute("aria-modal", "true");
  await expect(page.locator("dialog[data-hg-ai-consent]")).toHaveCount(0);
  await expect(page.locator(".hg-ask-ai-launcher")).toBeHidden();
  // Reading and native search remain interactive before making any AI choice.
  await page.locator("[data-td-shell-search-open]").first().click();
  await expect(page.locator("#td-shell-search .td-shell-search__input")).toBeFocused();
  await page.locator("#td-shell-search .td-shell-search__input").press("Escape");
  expect(requests).toHaveLength(0);
  await notice.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requests.length).toBe(1);
  await expect(notice).toBeHidden();
  await expect(page.locator(".hg-ask-ai-launcher")).toBeVisible();
  await expect.poll(() => page.evaluate(() => window.__kapaCalls || [])).toContainEqual([
    "open", { mode: "ai", query: "", submit: false }
  ]);
});


for (const dismiss of ["button", "escape"]) {
  test(`dismissal via ${dismiss} survives navigation and a fresh tab without granting AI`, async ({ page }) => {
    const requests = [];
    await page.context().route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
      requests.push(route.request().url());
      await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
    });
    await page.goto(AI_ORIGIN + "/docs/");
    await page.locator(".hg-ask-ai-launcher").click();
    if (dismiss === "button") await page.locator("[data-hg-ai-cancel]").click();
    else await page.locator("[data-hg-ai-continue]").press("Escape");
    await page.goto(AI_ORIGIN + "/cn/docs/");
    await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
    await expect(page.locator(".hg-ask-ai-launcher")).toBeVisible();
    await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
    await page.reload();
    await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
    const fresh = await page.context().newPage();
    await fresh.goto(AI_ORIGIN + "/docs/");
    await expect(fresh.locator("[data-hg-ai-consent]")).toBeHidden();
    await fresh.locator(".hg-ask-ai-launcher").click();
    await expect(fresh.locator("[data-hg-ai-consent]")).toBeVisible();
    await expect(fresh.locator("[data-hg-ai-continue]")).toBeFocused();
    expect(requests).toHaveLength(0);
    await fresh.close();
    await page.locator("[data-td-shell-search-open]").first().click();
    await page.locator("#td-shell-search .td-shell-search__input").fill("zzzxqnonexistentzzzxq");
    await page.getByRole("option").filter({ hasText: /Ask AI|询问 AI|问 AI/ }).click();
    await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
    expect(requests).toHaveLength(0);
  });
}

for (const loaded of [false, true]) {
  test(`clearing stored permission and reloading resets vendor state (${loaded ? "after" : "before"} loading)`, async ({ page }) => {
    const requests = [];
    await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
      requests.push(route.request().url());
      await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
    });
    await page.goto(AI_ORIGIN + "/docs/");
    await page.evaluate(() => {
      const config = JSON.parse(document.querySelector("#hg-ai-config").textContent);
      localStorage.setItem('hg-ai-consent:v2:' + config.websiteId, 'granted');
      localStorage.setItem('unrelated', 'preserve');
    });
    await page.reload();
    await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
    expect(requests).toHaveLength(0);
    if (loaded) {
      await page.locator(".hg-ask-ai-launcher").click();
      await expect.poll(() => requests.length).toBe(1);
      await expect(page.locator(".hg-ask-ai-launcher")).toHaveAttribute("data-hg-ai-state", "ready");
    }
    await page.evaluate(() => {
      const config = JSON.parse(document.querySelector("#hg-ai-config").textContent);
      localStorage.removeItem('hg-ai-consent:v2:' + config.websiteId);
    });
    await page.reload();
    await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
    await expect(page.locator(".hg-ask-ai-launcher")).toBeVisible();
    await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
    await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
    expect(await page.evaluate(() => window.__kapaCalls)).toBeUndefined();
    expect(await page.evaluate(() => localStorage.getItem('unrelated'))).toBe('preserve');
    expect(requests).toHaveLength(loaded ? 1 : 0);
  });
}

test("blocked adapter leaves consent and launcher hidden and native search usable", async ({ page }) => {
  const requests = [];
  await page.route("**/js/kapa-adapter*.js", route => route.abort());
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", route => {
    requests.push(route.request().url());
    return route.abort();
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await expect(page.locator(".hg-ask-ai-launcher")).toBeHidden();
  await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
  await page.locator("[data-td-shell-search-open]").first().click();
  await expect(page.locator("#td-shell-search .td-shell-search__input")).toBeFocused();
  expect(requests).toHaveLength(0);
});


for (const loaded of [false, true]) {
  test(`clearing stored permission synchronizes sibling tabs (${loaded ? "loaded vendor" : "before loading"})`, async ({ page }) => {
    const requests = [];
    const fulfillBundle = async route => {
      requests.push(route.request().url());
      await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
    };
    await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", fulfillBundle);
    await page.context().route("https://widget.kapa.ai/kapa-widget.bundle.js*", fulfillBundle);
    await page.goto(AI_ORIGIN + "/docs/");
    await page.evaluate(() => {
      const config = JSON.parse(document.querySelector("#hg-ai-config").textContent);
      localStorage.setItem('hg-ai-consent:v2:' + config.websiteId, 'granted');
    });
    await page.reload();
    const sibling = await page.context().newPage();
    await sibling.goto(AI_ORIGIN + "/cn/docs/");
    await expect(sibling.locator("[data-hg-ai-consent]")).toBeHidden();
    if (loaded) {
      await page.locator(".hg-ask-ai-launcher").click();
      await sibling.locator(".hg-ask-ai-launcher").click();
      await expect.poll(() => requests.length).toBe(2);
      await expect(sibling.locator(".hg-ask-ai-launcher")).toHaveAttribute("data-hg-ai-state", "ready");
    }
    const reloaded = sibling.waitForEvent("load");
    await page.evaluate(() => {
      const config = JSON.parse(document.querySelector("#hg-ai-config").textContent);
      localStorage.removeItem('hg-ai-consent:v2:' + config.websiteId);
    });
    await reloaded;
    await expect(sibling.locator("[data-hg-ai-consent]")).toBeHidden();
    await sibling.locator(".hg-ask-ai-launcher").click();
    await expect(sibling.locator("[data-hg-ai-consent]")).toBeVisible();
    await expect(sibling.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
    expect(await sibling.evaluate(() => window.__kapaCalls)).toBeUndefined();
    expect(requests).toHaveLength(loaded ? 2 : 0);
    await sibling.close();
  });
}


test("grant synchronizes stale disclosure tabs without autoloading AI", async ({ page }) => {
  const requests = [];
  const fulfillBundle = async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  };
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", fulfillBundle);
  await page.context().route("https://widget.kapa.ai/kapa-widget.bundle.js*", fulfillBundle);
  await page.goto(AI_ORIGIN + "/docs/");
  const sibling = await page.context().newPage();
  await sibling.goto(AI_ORIGIN + "/cn/docs/");
  await expect(sibling.locator("[data-hg-ai-consent]")).toBeHidden();
  await sibling.locator(".hg-ask-ai-launcher").click();
  await expect(sibling.locator("[data-hg-ai-consent]")).toBeVisible();
  await page.locator(".hg-ask-ai-launcher").click();
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requests.length).toBe(1);
  await expect(sibling.locator("[data-hg-ai-consent]")).toBeHidden();
  await expect(sibling.locator(".hg-ask-ai-launcher")).toBeVisible();
  await expect(sibling.locator("[data-hg-ai-revoke]")).toHaveCount(0);
  await expect(sibling.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  expect(requests).toHaveLength(1);
  await sibling.close();
});


test("blocked storage page-only consent expires after reload", async ({ page }) => {
  const requests = [];
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", {
      get() { throw new DOMException("Storage disabled", "SecurityError"); },
    });
  });
  await page.route("https://widget.kapa.ai/kapa-widget.bundle.js*", async route => {
    requests.push(route.request().url());
    await route.fulfill({ status: 200, contentType: "text/javascript", body: mockBundle });
  });
  await page.goto(AI_ORIGIN + "/docs/");
  await page.locator(".hg-ask-ai-launcher").click();
  await page.locator("[data-hg-ai-continue]").click();
  await expect.poll(() => requests.length).toBe(1);
  await expect(page.locator(".hg-ask-ai-launcher")).toHaveAttribute("data-hg-ai-state", "ready");
  await page.reload();
  await expect(page.locator("[data-hg-ai-consent]")).toBeHidden();
  await page.locator(".hg-ask-ai-launcher").click();
  await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
  await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
  await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
  expect(await page.evaluate(() => window.__kapaCalls)).toBeUndefined();
  expect(requests).toHaveLength(1);
});

for (const reducedMotion of ["no-preference", "reduce"]) {
  test(`the home Ask AI launcher follows the introduction in ${reducedMotion} mode`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion });
    await page.goto(AI_ORIGIN + "/");
    const launcher = page.locator(".hg-ask-ai-launcher");
    await expect(launcher).toBeInViewport();
    await page.locator('#hg-stack button[data-layer="0"]').click();
    await expect(page.locator("#beat-database h2")).toBeInViewport();
    await expect(launcher).toBeHidden();
    await page.locator("#community").scrollIntoViewIfNeeded();
    await expect(launcher).toBeHidden();
    await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await expect(page.locator("#hero h1")).toBeInViewport();
    await expect(launcher).toBeInViewport();
  });
}

test("closing AI consent after leaving the introduction returns focus to the page", async ({ page }) => {
  await page.goto(AI_ORIGIN + "/cn/");
  await page.locator(".hg-ask-ai-launcher").click();
  await page.locator("#community").scrollIntoViewIfNeeded();
  const readingPosition = await page.evaluate(() => scrollY);
  await page.locator("[data-hg-ai-cancel]").click();
  await expect(page.locator("main")).toBeFocused();
  expect(await page.evaluate(() => scrollY)).toBe(readingPosition);
});

test("the document Ask AI launcher remains available while reading", async ({ page }) => {
  await page.goto(AI_ORIGIN + "/docs/introduction/");
  const launcher = page.locator(".hg-ask-ai-launcher");
  await expect(launcher).toBeInViewport();
  await page.evaluate(() => scrollTo({ top: document.body.scrollHeight, behavior: "instant" }));
  expect(await page.evaluate(() => scrollY)).toBeGreaterThan(0);
  await expect(launcher).toBeInViewport();
});

for (const route of ["/", "/cn/", "/docs/", "/cn/docs/"]) {
  test(`visiting ${route} keeps consent hidden and AI offline until activation`, async ({ page }) => {
    const requests = [];
    await page.route(/https:\/\/[^/]*kapa\.ai\//, route => {
      requests.push(route.request().url());
      return route.abort();
    });
    await page.goto(AI_ORIGIN + route);
    const notice = page.locator("[data-hg-ai-consent]");
    await expect(page.locator(".hg-ask-ai-launcher")).toBeVisible();
    await expect(notice).toBeHidden();
    await expect(page.locator("[data-hg-ai-revoke]")).toHaveCount(0);
    await expect(page.locator("script[data-hg-kapa-widget]")).toHaveCount(0);
    expect(requests).toEqual([]);
    await page.locator(".hg-ask-ai-launcher").click();
    await expect(notice).toBeVisible();
    await expect(page.locator("[data-hg-ai-continue]")).toBeFocused();
    expect(requests).toEqual([]);
  });
}

for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test(`Ask AI stays visible below broad search results at ${viewport.width}px`, async ({ page }) => {
    await page.setViewportSize(viewport);
    const requests = [];
    await page.route(/https:\/\/[^/]*kapa\.ai\//, route => {
      requests.push(route.request().url());
      return route.abort();
    });
    await page.goto(AI_ORIGIN + "/docs/");
    await page.locator("[data-td-shell-search-open]").first().click();
    await page.locator("#td-shell-search .td-shell-search__input").fill("hugegraph");
    await expect.poll(() => page.getByRole("option").count()).toBeGreaterThan(5);
    const action = page.getByRole("option").filter({ hasText: /Ask AI|询问 AI|问 AI/ });
    await expect(action).toBeVisible();
    // A click can scroll its target into view; measure before clicking so this
    // catches an action hidden below the initial search results viewport.
    await expect.poll(() => action.evaluate(node => {
      const box = node.getBoundingClientRect();
      const dialog = node.closest('[role="dialog"], dialog').getBoundingClientRect();
      return box.top >= Math.max(0, dialog.top) && box.bottom <= Math.min(innerHeight, dialog.bottom) &&
        box.left >= Math.max(0, dialog.left) && box.right <= Math.min(innerWidth, dialog.right);
    })).toBe(true);
    // Keyboard scrolling must keep the last document above the action too.
    const input = page.locator("#td-shell-search .td-shell-search__input");
    await input.press("Control+End");
    await input.press("ArrowUp");
    const selected = page.locator('[role="option"][aria-selected="true"]');
    await expect(selected).not.toContainText("Ask AI:");
    expect(await selected.evaluate(node => {
      const box = node.getBoundingClientRect();
      const actionGroup = document.querySelector('[aria-labelledby="td-shell-search-group-actions"]');
      return box.bottom <= actionGroup.getBoundingClientRect().top;
    })).toBe(true);
    await action.click();
    await expect(page.locator("[data-hg-ai-consent]")).toBeVisible();
    expect(requests).toEqual([]);
  });
}

// This content is mounted only in ai-enabled.yaml. Exercise Expo's native
// shell contract without publishing an example album on the production site.
for (const locale of ['en', 'cn']) {
  for (const width of [1440, 390]) {
    test(`${locale} Expo fixture keeps native shell navigation and gallery controls at ${width}px`, async ({ page }) => {
      const prefix = locale === 'cn' ? '/cn' : '';
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(`${AI_ORIGIN}${prefix}/e2e-expo/album/`);
      await expect(page.locator('body')).toHaveClass(/td-expo-shell/);
      await expect(page.locator('.td-nav-brand')).toHaveAttribute('aria-label', /HugeGraph/);
      const manifest = await page.locator('#td-action-manifest').evaluate(node => JSON.parse(node.textContent));
      // An explicitly empty list must disable defaults instead of restoring them.
      expect(manifest.quickLinks).toEqual([]);
      const sidebar = page.locator('#td-shell-sidebar');
      if (width < 768) {
        const opener = page.locator('[data-td-shell-drawer-open]');
        await expect(opener).toBeVisible();
        await opener.click();
        await expect(page.locator('html')).toHaveAttribute('data-td-shell-drawer', 'open');
        await expect(sidebar).toBeVisible();
        await expect(sidebar.locator('.td-shell-tree__link[aria-current="page"]')).toBeVisible();
        await page.locator('button[data-td-shell-drawer-close]').click();
      } else {
        await expect(sidebar).toBeVisible();
        await expect(sidebar.locator('.td-shell-tree__link[aria-current="page"]')).toBeVisible();
      }
      await page.locator('[data-td-shell-search-open]').first().click();
      const search = page.locator('#td-shell-search');
      await expect(search).toBeVisible();
      await page.locator('#td-shell-search .td-shell-search__input').fill('RocksDB');
      const pageResult = search.getByRole('option').filter({ has: page.locator('.td-shell-search__item-excerpt') })
        .filter({ hasText: /RocksDB/i }).first();
      await expect(pageResult).toBeVisible();
      await page.keyboard.press('Escape');
      await expect(search).toBeHidden();
      const expo = page.locator('[data-td-expo]');
      const image = expo.locator('[data-td-expo-image] img');
      await expect(image).toHaveCount(1);
      await expect.poll(() => image.evaluate(node => node.complete && node.naturalWidth > 0)).toBe(true);
      await expect(expo.locator('[data-td-expo-controls]')).toBeVisible();
      await expo.locator('input[data-td-expo-mode="cards"]').locator('..').click();
      await expect(expo).toHaveAttribute('data-td-expo-mode', 'cards');
      const opener = expo.locator('[data-td-expo-image]');
      await opener.click();
      const viewer = page.locator('[data-td-expo-viewer]');
      await expect(viewer).toBeVisible();
      await expect.poll(() => viewer.locator('[data-td-expo-full]')
        .evaluate(node => node.complete && node.naturalWidth > 0)).toBe(true);
      await page.keyboard.press('Escape');
      await expect(viewer).toBeHidden();
      await expect(opener).toBeFocused();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    });
  }
}

test('Expo example content is absent from production and AI-disabled artifacts', async ({ request }) => {
  for (const prefix of ['', '/cn']) {
    expect((await request.get(`${prefix}/e2e-expo/album/`)).status()).toBe(404);
    if (process.env.AI_DISABLED_SITE_ROOT) {
      expect((await request.get(`http://127.0.0.1:4175${prefix}/e2e-expo/album/`)).status()).toBe(404);
    }
  }
});


// Hugo's exact version/group selection is covered by ai-version-config.test.cjs.
// Exercise the browser handoff at the adapter boundary without an external index.
for (const rememberedConsent of [false, true]) {
  test(`an unindexed version keeps Ask AI local with consent=${rememberedConsent}`, async ({ page }) => {
    const externalRequests = [];
    await page.route(/https:\/\/[^/]*(?:kapa\.ai|hcaptcha\.com)\//, route => {
      externalRequests.push(route.request().url());
      return route.abort();
    });
    await page.route(AI_ORIGIN + "/docs/", async route => {
      const response = await route.fetch();
      const body = (await response.text()).replace(
        /(<script[^>]+id="?hg-ai-config"?[^>]*>)([\s\S]*?)(<\/script>)/,
        (_, open, value, close) => {
          const config = JSON.parse(value);
          config.version = '1.3';
          config.sourceGroupId = '';
          config.labels.version = 'Answers use the 1.3 documentation';
          config.labels.unavailable = 'Ask AI has no documentation index for 1.3 yet. Please use local search.';
          return open + JSON.stringify(config) + close;
        },
      );
      await route.fulfill({ response, body });
    });
    if (rememberedConsent) {
      await page.addInitScript(() => localStorage.setItem(
        'hg-ai-consent:v2:0b277570-4740-451e-96fa-1e4ac1ac5e88', 'granted',
      ));
    }
    await page.goto(AI_ORIGIN + "/docs/");
    const launcher = page.locator('.hg-ask-ai-launcher');
    await expect(launcher).toBeVisible();
    await launcher.click();
    await expect(page.locator('[data-hg-ai-status]')).toContainText('no documentation index for 1.3');
    await expect(page.locator('[data-hg-ai-consent]')).toBeHidden();
    await page.locator('[data-td-shell-search-open]').first().click();
    await page.locator('#td-shell-search .td-shell-search__input').fill('auth');
    await page.getByRole('option').filter({ hasText: 'Ask AI:' }).click();
    await expect(page.locator('[data-hg-ai-status]')).toBeVisible();
    await expect(launcher).toBeFocused();
    await expect(page.locator('script[data-hg-kapa-widget]')).toHaveCount(0);
    expect(await page.evaluate(() => typeof window.Kapa)).toBe('undefined');
    expect(externalRequests).toEqual([]);
  });
}
