module.exports = {
  root: true,
  env: {
    browser: true,
    es2021: true,
    node: true
  },
  extends: [
    'eslint:recommended',
    'plugin:vue/vue3-recommended',
    // Prettier 配置必须放在最后，覆盖之前与格式化相关的规则
    'prettier'
  ],
  parserOptions: {
    ecmaVersion: 'latest',
    sourceType: 'module'
  },
  // 添加 Prettier 插件（可选，用于在 ESLint 中显示 Prettier 错误）
  plugins: ['prettier'],
  rules: {
    // ==================== Prettier 集成 ====================
    // 将 Prettier 格式化错误作为 ESLint 错误显示
    'prettier/prettier': 'error',

    // ==================== 可能错误 ====================
    'no-console': process.env.NODE_ENV === 'production' ? 'warn' : 'off',
    'no-debugger': process.env.NODE_ENV === 'production' ? 'error' : 'off',
    'no-unused-vars': [
      'warn',
      {
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_',
        ignoreRestSiblings: true
      }
    ],

    // ==================== 最佳实践 ====================
    eqeqeq: ['error', 'always'],
    'no-eval': 'error',
    'no-implied-eval': 'error',
    'no-new-func': 'error',
    'no-var': 'error',
    'prefer-const': 'warn',

    // ==================== 代码风格（由 Prettier 处理）====================
    // 以下规则交给 Prettier 处理，ESLint 不再检查
    indent: 'off',
    quotes: 'off',
    semi: 'off',
    'comma-dangle': 'off',
    'object-curly-spacing': 'off',
    'array-bracket-spacing': 'off',
    'arrow-spacing': 'off',

    // ==================== ES6 ====================
    'no-duplicate-imports': 'warn',
    'no-useless-constructor': 'error',

    // ==================== Vue 特定规则（部分由 Prettier 处理）====================
    // 允许单词组件名
    'vue/multi-word-component-names': 'off',
    // 以下格式化相关规则由 Prettier 处理
    'vue/max-attributes-per-line': 'off',
    'vue/singleline-html-element-content-newline': 'off',
    'vue/html-closing-bracket-newline': 'off',
    'vue/html-indent': 'off',
    'vue/require-toggle-inside-transition': 'off',
    // 允许使用 v-html (已通过 sanitize 处理)
    'vue/no-v-html': 'off',
    // 允许 require-default-prop 为可选
    'vue/require-default-prop': 'off'
  },
  globals: {
    // Node.js 全局变量
    module: 'readonly',
    require: 'readonly',
    __dirname: 'readonly',
    __filename: 'readonly',

    // 浏览器全局变量
    window: 'readonly',
    document: 'readonly',
    navigator: 'readonly',
    localStorage: 'readonly',
    sessionStorage: 'readonly',
    fetch: 'readonly',
    URL: 'readonly'
  }
}
