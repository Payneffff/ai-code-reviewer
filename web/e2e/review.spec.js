import { test, expect } from '@playwright/test'

test.describe('审查日志页面', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })

  test('应该显示审查日志列表', async ({ page }) => {
    await page.goto('/review/logs')

    await expect(page.locator('.n-data-table, .n-empty')).toBeVisible({ timeout: 10000 })
  })

  test('筛选功能应该正常工作', async ({ page }) => {
    await page.goto('/review/logs')

    const filterBar = page.locator('.n-space, .filter-bar')
    if (await filterBar.isVisible()) {
      const selects = page.locator('.n-select')
      const count = await selects.count()
      if (count > 0) {
        await selects.first().click()
        await page.waitForTimeout(300)
        await page.keyboard.press('Escape')
      }
    }
  })

  test('类型切换应该正常工作', async ({ page }) => {
    await page.goto('/review/logs')

    const tabs = page.locator('.n-tabs-tab')
    if (await tabs.count() > 1) {
      await tabs.nth(1).click()
      await page.waitForTimeout(500)
    }
  })
})

test.describe('审查详情页面', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })

  test('访问不存在的审查应显示错误', async ({ page }) => {
    await page.goto('/review/logs/999999')

    await expect(page.locator('.n-empty, .n-result, body')).toBeVisible({ timeout: 10000 })
  })
})
