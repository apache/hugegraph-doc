const { test, expect } = require('./artifact-test');

// Each catalogue uses its own page and storage. Keep the existing worker cap
// while allowing the long matrix to use both workers when other files finish.
test.describe.configure({ mode: 'parallel' });

async function expectConfigurationCatalog(page, route, wideCount, ordinaryCount, environmentKeys = false, fieldsCount = 0) {
  await page.goto(route);
  // Optional/deprecated catalogues still need readable identifiers
  // when readers explicitly expand them. Open through their UI.
  for (const details of await page.locator('.td-content details').all()) {
    if (!await details.evaluate(node => node.open)) await details.locator(':scope > summary').click();
  }
  await page.evaluate(() => document.fonts.ready);
  const tables = page.locator('.td-content table.td-table--wide');
  await expect(tables).toHaveCount(wideCount);
  await expect(page.locator('.td-content table:not(.td-table--wide)')).toHaveCount(ordinaryCount);
  const groups = page.locator('.td-content .td-fields');
  await expect(groups).toHaveCount(fieldsCount);
  for (let i = 0; i < fieldsCount; i++) {
    await expect(groups.nth(i).locator('.td-field')).not.toHaveCount(0);
  }
  const fields = await page.locator('.td-content .td-field').evaluateAll(nodes => nodes.map(node => ({
    id: node.id,
    name: node.querySelector('.td-field__name').textContent.trim(),
    searchEntry: node.dataset.tdSearchEntry,
    defaultValue: node.querySelector('.td-field__meta-value')?.textContent.trim(),
    nameFont: parseFloat(getComputedStyle(node.querySelector('.td-field__name')).fontSize),
    nameLines: (() => {
      const range = document.createRange();
      range.selectNodeContents(node.querySelector('.td-field__name'));
      return new Set(Array.from(range.getClientRects(), rect => Math.round(rect.top))).size;
    })(),
    description: node.querySelector('.td-field__description').textContent.trim(),
    font: parseFloat(getComputedStyle(node.querySelector('.td-field__description')).fontSize)
  })));
  expect(new Set(fields.map(field => field.id)).size).toBe(fields.length);
  for (const field of fields) {
    expect(field.id).toBeTruthy();
    expect(field.name).toBeTruthy();
    expect(field.searchEntry).toBe(field.name);
    // Field lists can wrap long names on narrow screens; every fragment must render.
    expect(field.nameLines, `${route}: ${field.name}`).toBeGreaterThan(0);
    expect(field.nameFont, `${route}: ${field.name}`).toBeGreaterThanOrEqual(14);
    if (environmentKeys && ['QDRANT_HOST', 'QDRANT_PORT', 'QDRANT_API_KEY', 'MILVUS_HOST', 'MILVUS_PORT', 'MILVUS_USER', 'MILVUS_PASSWORD'].includes(field.name)) {
      expect(field.defaultValue).toBeTruthy();
    } else {
      expect(field.description).toBeTruthy();
    }
    expect(field.font).toBeGreaterThanOrEqual(14);
  }
  if (route.endsWith('/config-backend-hstore/')) {
    const chinese = route.startsWith('/cn/');
    const routeLabels = chinese
      ? ['独立 backend=rocksdb', 'HStore 无 0xFFFE 旧行', '符合条件且父卷集中挂载', '符合条件且磁盘分处多机', '有数据副本缺少本地分区注册', '归属不明或不满足条件']
      : ['Standalone backend=rocksdb', 'HStore with no 0xFFFE rows', 'Eligible, co-mounted volumes', 'Eligible, separate hosts', 'Populated voter missing registration', 'Uncertain or ineligible source'];
    const routeTable = page.locator('.td-content table:not(.td-table--wide)').filter({
      has: page.getByRole('cell', { name: routeLabels[0], exact: true })
    });
    await expect(routeTable).toHaveCount(1);
    await expect(routeTable.locator('tbody tr > td:first-child')).toHaveText(routeLabels);
    await expect(routeTable.locator('tbody tr > td:nth-child(2)')).toContainText(chinese
      ? [/跳过下列 HStore 命令/, /通过常规离线检查/, /--check.*--stage/, /--report.*--plan.*--stage-local.*--verify/, /--pd/, /立即停止.*保留原始数据/]
      : [/Skip these HStore commands/, /stock preflight/, /--check.*--stage/, /--report.*--plan.*--stage-local.*--verify/, /--pd/, /Stop\. Preserve originals/]);
    const exits = chinese ? ['退出 0', '退出 2', '其他非零退出'] : ['Exit 0', 'Exit 2', 'Other nonzero exit'];
    const exitTable = page.locator('.td-content table:not(.td-table--wide)').filter({
      has: page.getByRole('cell', { name: exits[0], exact: true })
    });
    await expect(exitTable).toHaveCount(1);
    await expect(exitTable.locator('tbody tr > td:first-child')).toHaveText(exits);
    await expect(exitTable.locator('tbody tr > td:nth-child(2)')).toContainText(chinese
      ? [/未发现不兼容前缀或无效映射.*保留备份/, /活动锁.*不得继续升级/, /同样按拒绝处理/]
      : [/No incompatible prefix or invalid mapping.*retain backups/, /active locks.*recheck before upgrading/, /refuse the upgrade/]);
  }
  for (const table of await tables.all()) {
    const wrapper = table.locator('..');
    await wrapper.scrollIntoViewIfNeeded();
    // AI provider matrices put environment keys in several columns; their
    // Purpose labels are prose and are allowed to wrap normally.
    const header = (await table.locator('thead th').first().textContent()).trim();
    const proseTable = /^(Store|Area|Feature|Result|Method|Method and path|方面|特性|检查结果|方法|方法与路径)$/i.test(header);
    const identifiers = environmentKeys
      ? table.locator('tbody td code').filter({ hasText: /^[A-Z][A-Z0-9_]*(?:=[^\s]+)?$/ })
      : proseTable
      ? table.locator('tbody td code').filter({ hasText: /^\S+$/ })
      : table.locator('tbody tr > td:first-child');
    if (!proseTable) expect(await identifiers.count()).toBeGreaterThan(0);
    const cells = await identifiers.evaluateAll(nodes => nodes.map(node => {
      const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
      const tops = [];
      let text;
      while ((text = walker.nextNode())) {
        if (!text.textContent.trim()) continue;
        const range = document.createRange();
        range.selectNodeContents(text);
        for (const rectangle of range.getClientRects()) {
          if (!tops.some(top => Math.abs(top - rectangle.top) < 1)) tops.push(rectangle.top);
        }
      }
      return { text: node.textContent.trim(), lines: tops.length,
        font: parseFloat(getComputedStyle(node).fontSize),
        rowHeight: node.closest('tr').getBoundingClientRect().height };
    }));
    for (const cell of cells) {
      if (proseTable) {
        expect(cell.lines, `${route}: ${cell.text}`).toBeGreaterThan(0);
      } else {
        expect(cell.lines, `${route}: ${cell.text}`).toBe(1);
      }
      expect(cell.font, `${route}: ${cell.text}`).toBeGreaterThanOrEqual(14);
      if (['gremlin.graph', 'hstore.partition_count', 'hbase.kerberos_enable'].includes(cell.text)) {
        expect(cell.rowHeight, `${route}: ${cell.text}`).toBeLessThan(100);
      } else if (cell.text === 'auth.audit_log_rate') {
        // Its full explanation is about 200 characters, so several
        // normal prose lines are expected; an 800px token column is not.
        expect(cell.rowHeight).toBeLessThan(200);
      }
    }
    const columnCount = await table.locator('thead th').count();
    const description = table.locator(`tbody tr > td:nth-child(${Math.min(3, columnCount)})`).first();
    await expect(description).not.toBeEmpty();
    expect(await description.evaluate(node => parseFloat(getComputedStyle(node).fontSize))).toBeGreaterThanOrEqual(14);
    if (await wrapper.evaluate(node => node.scrollWidth > node.clientWidth + 1)) {
      await expect(wrapper).toHaveAttribute('tabindex', '0');
      await wrapper.focus();
      await wrapper.press('ArrowRight');
      await expect.poll(() => wrapper.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
    }
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
}

for (const language of ['en', 'cn']) {
  for (const preset of ['slate', 'paper']) {
    for (const theme of ['light', 'dark']) {
      for (const width of [1440, 768, 390]) {
        test(`${language} ${preset} ${theme} PD environment descriptions stay readable and scrollable at ${width}px`, async ({ page }) => {
          await page.setViewportSize({ width, height: 1000 });
          await page.addInitScript(({ preset, theme }) => {
            localStorage.setItem('td-preset', preset);
            localStorage.setItem('td-color-theme', theme);
          }, { preset, theme });
          const prefix = language === 'cn' ? '/cn' : '';
          await page.goto(`${prefix}/docs/quickstart/hugegraph/hugegraph-pd/`);
          const table = page.locator('table.td-table--wide').filter({ hasText: 'HG_PD_AUTH_SECRET_KEY' });
          const wrapper = table.locator('..');
          await wrapper.scrollIntoViewIfNeeded();

          const assertReadable = async () => {
            const measurements = await table.evaluate(node => {
              const description = node.querySelector('tbody td:last-child');
              return {
                descriptionWidth: description.getBoundingClientRect().width,
                descriptionFont: parseFloat(getComputedStyle(description).fontSize),
                firstRowHeight: node.querySelector('tbody tr').getBoundingClientRect().height,
                viewport: node.parentElement.clientWidth,
                scrollWidth: node.parentElement.scrollWidth
              };
            });
            // Fixed technical identifiers must not squeeze prose into a few
            // characters per line, or require reducing the prose font size.
            expect(measurements.descriptionWidth).toBeGreaterThanOrEqual(288);
            expect(measurements.descriptionFont).toBeGreaterThanOrEqual(14);
            expect(measurements.firstRowHeight).toBeLessThan(100);
            expect(measurements.scrollWidth).toBeGreaterThan(measurements.viewport);
            await expect(wrapper).toHaveAttribute('tabindex', '0');
            await wrapper.focus();
            await wrapper.press('ArrowRight');
            await expect.poll(() => wrapper.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
            expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
            return measurements;
          };
          const expanded = await assertReadable();
          if (width === 1440) {
            const toggle = page.locator('[data-td-shell-right-toggle]').first();
            await toggle.click();
            await expect.poll(() => wrapper.evaluate(node => node.clientWidth)).toBeGreaterThan(expanded.viewport);
            await assertReadable();
          }
          await expect(table).toContainText('management.endpoints.web.exposure.include');
          await expect(table).toContainText('HG_PD_AUTH_SECRET_KEY');
        });
      }
    }
  }
}

// Removing a global table override must preserve other authored configuration
// references too. Only their technical tables opt into OINK's wide layout.
for (const language of ['en', 'cn']) {
  for (const preset of ['slate', 'paper']) {
    for (const theme of ['light', 'dark']) {
      for (const width of [1440, 390]) {
        test(`${language} ${preset} ${theme} configuration identifiers remain intact at ${width}px`, async ({ page }) => {
          await page.setViewportSize({ width, height: 1000 });
          await page.addInitScript(({ preset, theme }) => {
            localStorage.setItem('td-preset', preset);
            localStorage.setItem('td-color-theme', theme);
          }, { preset, theme });
          const prefix = language === 'cn' ? '/cn' : '';
          for (const [route, wideCount, ordinaryCount, fieldsCount] of [
            ['config-backend-hbase', 1, 1, 4], ['config-backend-hstore', 3, 3, 1], ['config-option', 12, 0, 4]
          ]) {
            await expectConfigurationCatalog(page, `${prefix}/docs/config/${route}/`, wideCount, ordinaryCount, false, fieldsCount);
          }
        });
        test(`${language} ${preset} ${theme} Computer configuration identifiers remain intact at ${width}px`, async ({ page }) => {
          await page.setViewportSize({ width, height: 1000 });
          await page.addInitScript(({ preset, theme }) => {
            localStorage.setItem('td-preset', preset);
            localStorage.setItem('td-color-theme', theme);
          }, { preset, theme });
          const prefix = language === 'cn' ? '/cn' : '';
          await expectConfigurationCatalog(page, `${prefix}/docs/quickstart/computing/hugegraph-computer-config/`, 2, 0, false, 33);
        });
      }
    }
  }
}


for (const language of ['en', 'cn']) {
  for (const width of [1440, 390]) {
    for (const [route, wideCount, ordinaryCount, environmentKeys, fieldsCount] of [
      ['hugegraph/hugegraph-hstore', 7, 1, false, 4],
      ['hugegraph/hugegraph-pd', 3, 1, false, 7],
      ['hugegraph-ai/config-reference', 3, 0, true, 5]
    ]) {
      test(`${language} ${route} technical references keep identifiers intact at ${width}px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 1000 });
        await page.addInitScript(() => {
          localStorage.setItem('td-preset', 'slate');
          localStorage.setItem('td-color-theme', 'light');
        });
        const prefix = language === 'cn' ? '/cn' : '';
        await expectConfigurationCatalog(page, `${prefix}/docs/quickstart/${route}/`, wideCount, ordinaryCount, environmentKeys, fieldsCount);
      });
    }
  }
}
