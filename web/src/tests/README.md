# 前端测试说明

## 测试概览

本项目使用 **Vitest** 作为测试框架，配合 **Vue Test Utils** 进行组件测试。

### 测试文件结构

```
web/src/tests/
├── setup.js         # 测试环境配置
├── api.test.js      # API 模块和 Store 测试
└── utils.test.js    # 工具函数测试
```

## 运行测试

### 运行所有测试

```bash
npm run test
```

### 运行测试并查看 UI

```bash
npm run test:ui
```

### 生成测试覆盖率报告

```bash
npm run test:coverage
```

## 测试覆盖范围

### API 模块测试 (`api.test.js`)

- **authApi**: 认证 API
  - 登录请求
  - 错误处理

- **projectsApi**: 项目 API
  - 获取项目列表
  - 创建项目

- **reviewApi**: 审查 API
  - 获取审查记录

- **authStore**: 认证状态管理
  - 初始状态
  - Token 管理
  - 用户信息管理
  - 登出功能

### 工具函数测试 (`utils.test.js`)

- **formatTimestamp**: 时间戳格式化
  - 秒级时间戳
  - ISO 字符串
  - 日期格式
  - 空值和无效值处理

- **formatRelativeTime**: 相对时间
  - 近期时间显示
  - 远期时间显示完整日期

- **formatFileSize**: 文件大小格式化
  - 字节、KB、MB、GB

- **formatNumber**: 数字格式化
  - 千分位分隔符

- **truncateText**: 文本截断
  - 超长文本处理

- **normalizeError**: 错误标准化
  - 网络错误
  - HTTP 错误（401, 404, 500）
  - 上下文信息

- **isRetryableError**: 可重试错误判断
  - 网络错误可重试
  - 5xx 错误可重试
  - 4xx 错误不可重试

## 测试编写规范

### 测试文件命名

- 单元测试: `*.test.js`
- 组件测试: `*.spec.js`

### 测试结构

```javascript
describe('模块名称', () => {
  beforeEach(() => {
    // 测试前准备
  })

  describe('功能分组', () => {
    it('应该...（期望行为）', () => {
      // 测试代码
      expect(result).toBe(expected)
    })
  })
})
```

### Mock 策略

1. **API 调用**: 使用 `vi.fn()` mock fetch API
2. **localStorage**: 使用 setup.js 中的 mock
3. **外部依赖**: 使用 `vi.mock()` 模拟

## 测试目标

- **单元测试覆盖率**: 目标 30%+
- **核心功能**: 重点测试工具函数和 API 模块
- **Store**: 测试状态管理的核心逻辑
- **工具函数**: 确保格式化和错误处理的正确性

## 注意事项

1. **避免组件测试**: 组件测试需要更多设置，优先测试核心逻辑
2. **Mock 外部依赖**: 所有外部 API 调用都需要 mock
3. **测试边界情况**: 测试空值、错误、边界值
4. **保持测试简单**: 单个测试应该只测试一个功能点
5. **使用描述性测试名称**: 测试名称应该清楚说明测试的目的

## 故障排查

### 测试失败

1. 检查 mock 是否正确设置
2. 确认测试数据格式正确
3. 查看错误信息和堆栈

### 覆盖率不足

1. 添加新的测试用例
2. 测试错误处理路径
3. 测试边界条件

## 相关文档

- [Vitest 官方文档](https://vitest.dev/)
- [Vue Test Utils 文档](https://test-utils.vuejs.org/)
- [项目测试文档](../../../docs/TEST_GUIDE.md)
