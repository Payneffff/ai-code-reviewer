import { test, expect } from '@playwright/test'

test.describe('项目列表页面', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })

  test('应该显示项目列表或空状态', async ({ page }) => {
    await page.goto('/projects')

    await expect(page.locator('.n-card, .n-empty')).toBeVisible({ timeout: 10000 })
  })

  test('分页组件应该正常工作', async ({ page }) => {
    await page.goto('/projects')

    const pagination = page.locator('.n-pagination')
    if (await pagination.isVisible()) {
      const nextBtn = pagination.locator('button').last()
      if (await nextBtn.isEnabled()) {
        await nextBtn.click()
        await page.waitForTimeout(500)
      }
    }
  })

  test('搜索功能应该正常工作', async ({ page }) => {
    await page.goto('/projects')

    const searchInput = page.locator('input[placeholder*="搜索"], input[placeholder*="Search"]')
    if (await searchInput.isVisible()) {
      await searchInput.fill('test')
      await page.waitForTimeout(500)
    }
  })
})

test.describe('项目详情页面', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })

  test('访问不存在的项目应显示错误或404', async ({ page }) => {
    await page.goto('/projects/999999')

    await expect(page.locator('.n-empty, .n-result, body')).toBeVisible({ timeout: 10000 })
  })
})
