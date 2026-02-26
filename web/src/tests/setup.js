/**
 * Vitest 测试环境设置
 */

import { vi } from 'vitest'

// Mock fetch API
global.fetch = vi.fn()

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
  get length() {
    return 0
  },
  key: vi.fn()
}

global.localStorage = localStorageMock

// Mock window.location
global.location = { href: 'http://localhost:5173' }
