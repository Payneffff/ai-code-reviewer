module.exports = {
  root: true,
  env: {
    browser: true,
    es2021: true,
    node: true
  },
  extends: [
    'eslint:recommended',
    'plugin:vue/vue3-recommended'
  ],
  parserOptions: {
    ecmaVersion: 'latest',
    sourceType: 'module'
  },
  rules: {
    // ==================== 可能错误 ====================
    'no-console': process.env.NODE_ENV === 'production' ? 'warn' : 'off',
    'no-debugger': process.env.NODE_ENV === 'production' ? 'error' : 'off',
    'no-unused-vars': ['warn', {
      argsIgnorePattern: '^_',
      varsIgnorePattern: '^_',
      ignoreRestSiblings: true
    }],

    // ==================== 最佳实践 ====================
    'eqeqeq': ['error', 'always'],
    'no-eval': 'error',
    'no-implied-eval': 'error',
    'no-new-func': 'error',
    'no-return-await': 'off',
    'require-await': 'off',
    'no-var': 'error',
    'prefer-const': 'warn',

    // ==================== 代码风格 ====================
    'indent': 'off',
    'quotes': ['warn', 'single', { avoidEscape: true }],
    'semi': ['error', 'never'],
    'comma-dangle': ['error', 'never'],
    'object-curly-spacing': 'off',
    'array-bracket-spacing': 'off',

    // ==================== ES6 ====================
    'arrow-spacing': 'off',
    'no-duplicate-imports': 'warn',
    'no-useless-constructor': 'error',
    'object-shorthand': 'off',
    'prefer-arrow-callback': 'off',

    // ==================== Vue 特定规则 ====================
    // 允许单词组件名
    'vue/multi-word-component-names': 'off',
    // 关闭过于严格的 HTML 规则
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
