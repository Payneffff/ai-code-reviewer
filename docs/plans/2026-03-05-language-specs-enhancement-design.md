# 语言规范优化设计文档

**日期**: 2026-03-05
**目标**: 提升代码审查语言规范的专业性和准确性

---

## 优化目标

1. **专业权威**：基于行业标准文档（阿里巴巴、Vue 官方、Airbnb 等）
2. **聚焦实用**：优先覆盖高频问题和常见错误
3. **可审查性**：每条规则都有明确的判断标准
4. **控制 Token**：每个语言 150-200 tokens

---

## 优化方案

**方案选择**：混合方案
- 核心规范来自权威文档（确保专业性）
- 重点强调常见错误模式（提高实用性）
- 保持精简（每条都是"高频问题"）

---

## 优化范围

### 优化语言（6 个）
- ✅ Java（阿里巴巴 Java 开发手册）
- ✅ SpringBoot（Spring Boot Best Practices）
- ✅ Vue2（Vue 官方风格指南）
- ✅ Vue3（Vue 3 Composition API 风格指南）
- ✅ Python（PEP 8 + Google Python Style Guide）
- ✅ JavaScript/TypeScript（Airbnb Style Guide）

### 保持不变（3 个）
- Go（保持当前 3-4 条）
- React（保持当前 3-4 条）
- Other（保持当前 3-4 条）

---

## 详细规范设计

### 1. Java 规范

```yaml
java: |-
  ### Java 特定要点（基于阿里巴巴规范）

  **命名规范**:
  - 类名使用 UpperCamelCase（如 UserService）
  - 方法名使用 lowerCamelCase（如 getUserById）
  - 常量全大写下划线（如 MAX_COUNT）

  **集合使用**:
  - 初始化集合时指定初始容量（避免扩容开销）
  - 使用 Arrays.asList() 返回的列表不可修改
  - 不要在 foreach 中进行 remove/add 操作（使用 Iterator）

  **并发安全**:
  - SimpleDateFormat 非线程安全，使用 DateTimeFormatter
  - HashMap 非线程安全，多线程使用 ConcurrentHashMap
  - ThreadLocal 使用后务必 remove()（避免内存泄漏）

  **异常处理**:
  - 捕获异常后不要记录后又抛出（避免重复日志）
  - 不要用异常来做流程控制
  - finally 块不要使用 return（会覆盖 try/catch 的返回值）

  **资源管理**:
  - 使用 try-with-resources 关闭资源（Connection, Stream 等）
  - 数据库连接、文件流等必须在 finally 中关闭

  **其他**:
  - 使用 StringBuilder 拼接字符串（循环中，+ 会产生大量临时对象）
```

**规则来源**：阿里巴巴 Java 开发手册 v1.7.0
**规则数量**：6 条
**Token 预估**：~180 tokens

---

### 2. SpringBoot 规范

```yaml
springboot: |-
  ### Spring Boot 特定要点

  **分层架构**:
  - Controller 只处理请求/响应，不包含业务逻辑
  - Service 处理业务逻辑，事务在 Service 层
  - Repository 只做数据访问，不包含业务逻辑

  **依赖注入**:
  - 优先使用构造器注入（保证不可变性和依赖完整）
  - 避免字段注入（难以测试，依赖不明确）
  - @RequiredArgsConstructor + final 字段（推荐）

  **事务管理**:
  - @Transactional 只在 public 方法上生效
  - 避免在事务中调用远程服务（可能导致长事务）
  - 指定 rollbackFor（默认只回滚 RuntimeException）

  **异常处理**:
  - 使用 @ControllerAdvice 统一异常处理
  - 不要吞掉异常（至少记录日志）
  - 返回统一的响应格式（code, message, data）

  **配置安全**:
  - 生产环境禁用 actuator 的敏感端点
  - 敏感配置使用 Jasypt 加密
  - profile 配置分离（dev, test, prod）

  **数据库**:
  - 避免 N+1 查询（使用 @EntityGraph 或 JOIN FETCH）
  - 单次查询不超过 1000 条（分页处理）
  - 索引字段不使用函数（会导致索引失效）
```

**规则来源**：Spring Boot Best Practices
**规则数量**：6 条
**Token 预估**：~190 tokens

---

### 3. Vue2 规范

```yaml
vue2: |-
  ### Vue2 特定要点（官方风格指南）

  **组件命名**:
  - 组件名使用多词（避免与 HTML 标签冲突）
  - PascalCase 用于组件定义，kebab-case 用于引用
  - 紧密耦合的子组件名以父组件名前缀

  **Props 定义**:
  - props 定义必须指定类型
  - 复杂对象使用 default 函数返回
  - 必须校验的 props 使用 validator 或对象形式

  **Data 规范**:
  - data 必须是函数（返回对象），避免组件复用数据污染
  - 组件内 data 只包含组件状态（不包含 props）

  **v-for 使用**:
  - v-for 必须配合 :key（使用唯一的 id，不用 index）
  - 避免在 v-for 中使用 v-if（优先用 computed）

  **组件通信**:
  - 父子通信：props down, events up
  - 兄弟通信：事件总线或 Vuex
  - 跨层级：provide/inject（谨慎使用）

  **Vuex 使用**:
  - mutation 只做同步修改，异步放 action
  - state 规范化（使用模块化）
  - getter 用于派生状态（computed 缓存）

  **性能优化**:
  - 使用 v-once 渲染静态内容
  - 大列表使用虚拟滚动
  - 频繁切换使用 keep-alive
```

**规则来源**：Vue 官方风格指南
**规则数量**：7 条
**Token 预估**：~200 tokens

---

### 4. Vue3 规范

```yaml
vue3: |-
  ### Vue3 特定要点（Composition API）

  **响应式 API**:
  - 基本类型用 ref，对象用 reactive
  - 模板中 ref 自动解包，script 中需要 .value
  - 避免直接解构 reactive（会失去响应性）

  **组件命名**:
  - 单文件组件使用 PascalCase（如 UserProfile.vue）
  - 组合式函数使用 camelCase 加 'use' 前缀（如 useUserApi）

  **Props 定义**:
  - 使用 defineProps 指定类型和默认值
  - 复杂类型使用工厂函数
  - 运行时校验和 TypeScript 类型定义同时使用

  **Emits 定义**:
  - 使用 defineEmits 声明可触发的事件
  - 事件名使用 kebab-case（如 user-updated）
  - 提供详细的 payload 类型

  **生命周期**:
  - 使用 onMounted, onUnmounted 等组合式 API
  - 不要在 setup 中使用 beforeCreate/created（已被 setup 替代）
  - onUnmounted 中清理副作用（定时器、事件监听）

  **组合式函数**:
  - 关注点分离（按功能拆分，而非按选项）
  - 返回对象包含 ref 和方法
  - 命名以 'use' 开头，易于识别

  **性能优化**:
  - 大列表使用虚拟滚动（vue-virtual-scroller）
  - 使用 computed 缓存计算结果
  - 使用 shallowRef/shallowReactive 优化大对象
```

**规则来源**：Vue 3 官方风格指南
**规则数量**：7 条
**Token 预估**：~190 tokens

---

### 5. Python 规范

```yaml
python: |-
  ### Python 特定要点（PEP 8）

  **代码风格（PEP 8）**:
  - 使用 4 空格缩进，不使用 Tab
  - 一行不超过 88 字符（Black 默认）
  - 导入顺序：标准库 → 第三方 → 本地，每组用空行分隔

  **类型提示**:
  - 公共函数必须添加类型提示（参数和返回值）
  - 复杂类型使用 typing 模块（List, Dict, Optional）
  - 使用 from __future__ import annotations（Python 3.7+）

  **异常处理**:
  - 避免裸 `except:`（至少指定 Exception）
  - 优先捕获具体异常（ValueError 而非 Exception）
  - except 块必须有处理逻辑（不能只 pass）

  **资源管理**:
  - 文件操作使用 with 语句（自动关闭）
  - 线程/进程使用 context manager 管理
  - 数据库连接使用连接池

  **异步编程**:
  - 异步函数中使用 asyncio.sleep() 而非 time.sleep()
  - 正确处理 asyncio.TimeoutError、CancelledError
  - 避免在异步函数中调用同步阻塞操作

  **安全性**:
  - SQL 查询使用参数化（防注入）
  - 敏感信息不记录日志（密码、token）
  - 使用 secrets 生成随机数（而非 random）
```

**规则来源**：PEP 8 + Google Python Style Guide
**规则数量**：6 条
**Token 预估**：~185 tokens

---

### 6. JavaScript/TypeScript 规范

```yaml
javascript: |-
  ### JavaScript/TypeScript 特定要点（Airbnb Style）

  **现代语法（ES6+）**:
  - 优先使用 const/let，不使用 var
  - 使用箭头函数（避免 this 绑定问题）
  - 使用解构赋值（对象、数组、参数）

  **类型安全（TypeScript）**:
  - 禁止使用 any（使用 unknown 或具体类型）
  - 函数参数和返回值必须指定类型
  - 接口定义使用 interface，对象用 type

  **异步处理**:
  - 使用 async/await 而非 Promise 链式调用
  - async 函数中必须 try-catch 捕获异常
  - 避免 Promise rejection 未处理

  **相等判断**:
  - 使用 === 而非 ==（避免类型转换）
  - 判断 null/undefined 使用 x == null（兼容两者）

  **对象和数组**:
  - 使用展开运算符复制对象和数组
  - 数组方法优先（map, filter, reduce 而非 for）
  - 对象属性简写（{ name } 而非 { name: name }）

  **模块化**:
  - 使用 ES6 模块（import/export）
  - 避免 default import（优先 named import）
  - 路径别名使用 @/ 前缀（避免相对路径地狱）

  **性能优化**:
  - 避免在渲染中创建新对象/函数
  - 使用 useMemo 缓存计算结果
  - 使用 useCallback 缓存回调函数
```

**规则来源**：Airbnb JavaScript Style Guide
**规则数量**：7 条
**Token 预估**：~195 tokens

---

## Token 使用评估

### 当前状态
- system_prompt: ~265 tokens
- 语言提示: ~180 tokens（6 语言 × 30 tokens）
- **总计**: ~445 tokens

### 优化后
- system_prompt: ~265 tokens（不变）
- 语言提示: ~1200 tokens（6 语言优化 + 3 语言保持）
- **总计**: ~1465 tokens

### 对比
- 增加: ~1020 tokens
- 仍在合理范围内（之前从 ~600 优化到 ~265）
- 每次审查增加约 1000 tokens
- **收益**: 规范专业性大幅提升

---

## 实施计划

详见：`docs/plans/2026-03-05-language-specs-implementation-plan.md`（待创建）

---

## 验证标准

1. ✅ 所有语言规范来自权威文档
2. ✅ 每个语言 6-8 条关键要点
3. ✅ 每条规则可审查（有明确标准）
4. ✅ Token 使用在预期范围内
5. ✅ YAML 语法正确
6. ✅ 提示词加载测试通过
7. ✅ 生产环境验证通过

---

## 回滚方案

```bash
# 快速回滚
git revert <commit-hash>
# 或
cp config/prompt_templates.yml.backup config/prompt_templates.yml
```

---

## 相关文档

- 设计文档：本文档
- 实施计划：待创建
- 生产验证：`docs/verification/production-verification-report-2026-03-05.md`
