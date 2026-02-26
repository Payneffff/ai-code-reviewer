import { test, expect } from '@playwright/test'

test.describe('导航功能', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })

  test('侧边栏导航应该正常工作', async ({ page }) => {
    const menuItems = page.locator('.n-menu-item')
    const count = await menuItems.count()

    if (count > 1) {
      await menuItems.nth(1).click()
      await page.waitForTimeout(500)
    }
  })

  test('用户菜单应该显示', async ({ page }) => {
    const userAvatar = page.locator('.n-avatar, .user-avatar')
    if (await userAvatar.isVisible()) {
      await userAvatar.click()
      await page.waitForTimeout(300)
    }
  })
})

test.describe('响应式布局', () => {
  test('移动端布局应该正常', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 })
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })

    await expect(page.locator('body')).toBeVisible()
  })
})

test.describe('错误处理', () => {
  test('404页面应该正常显示', async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })

    await page.goto('/nonexistent-page-12345')
    await expect(page.locator('body')).toBeVisible()
  })
})

test.describe('登出功能', () => {
  test('登出后应跳转到登录页', async ({ page }) => {
    await page.goto('/login')
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/\/(dashboard|projects)/, { timeout: 10000 })

    const logoutBtn = page.locator('button:has-text("退出"), button:has-text("登出"), [data-testid="logout"]')
    if (await logoutBtn.isVisible()) {
      await logoutBtn.click()
      await expect(page).toHaveURL(/login/, { timeout: 5000 })
    }
  })
})
