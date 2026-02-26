import { test, expect } from '@playwright/test'

test.describe('登录页面', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
  })

  test('应该显示登录表单', async ({ page }) => {
    await expect(page.locator('input[type="text"]')).toBeVisible()
    await expect(page.locator('input[type="password"]')).toBeVisible()
    await expect(page.locator('button[type="submit"]')).toBeVisible()
  })

  test('登录失败应显示错误信息', async ({ page }) => {
    await page.locator('input[type="text"]').fill('wronguser')
    await page.locator('input[type="password"]').fill('wrongpass')
    await page.locator('button[type="submit"]').click()

    await expect(page.locator('.n-message')).toBeVisible({ timeout: 5000 })
  })

  test('成功登录后应跳转到首页', async ({ page }) => {
    await page.locator('input[type="text"]').fill('admin')
    await page.locator('input[type="password"]').fill('1234QWer!')
    await page.locator('button[type="submit"]').click()

    await expect(page).toHaveURL(/\/(dashboard|projects)/, { timeout: 10000 })
  })
})

test.describe('认证守卫', () => {
  test('未登录访问受保护页面应跳转到登录页', async ({ page }) => {
    await page.goto('/projects')
    await expect(page).toHaveURL(/login/, { timeout: 5000 })
  })
})
