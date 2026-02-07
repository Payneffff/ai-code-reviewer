module.exports = {
  root: true,
  env: {
    browser: true,
    es2021: true,
    node: true
  },
  extends: [
    'eslint:recommended'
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
    'eqeqeq': ['error', 'always'], // 要求使用 === 和 !==
    'no-eval': 'error', // 禁止使用 eval
    'no-implied-eval': 'error',
    'no-new-func': 'error',
    'no-return-await': 'warn', // 避免不必要的 await
    'require-await': 'warn', // 禁止使用不带 await 的 async 函数
    'no-var': 'error', // 要求使用 const 或 let
    'prefer-const': 'error', // 要求使用 const 声明不会被重新赋值的变量

    // ==================== 变量声明 ====================
    'no-delete-var': 'error',

    // ==================== 代码风格 ====================
    'indent': ['warn', 2, { SwitchCase: 1 }], // 使用 2 空格缩进
    'quotes': ['warn', 'single', { avoidEscape: true }], // 优先使用单引号
    'semi': ['error', 'never'], // 不使用分号
    'comma-dangle': ['error', 'never'], // 禁止尾随逗号
    'object-curly-spacing': ['warn', 'always'], // 对象字面量中花括号内使用空格
    'array-bracket-spacing': ['warn', 'never'], // 数组方括号内不使用空格

    // ==================== ES6 ====================
    'arrow-spacing': ['warn', { before: true, after: true }], // 箭头函数前后加空格
    'no-duplicate-imports': 'error', // 禁止重复导入
    'no-useless-constructor': 'error', // 禁止不必要的构造函数
    'object-shorthand': ['warn', 'always'], // 使用对象方法简写
    'prefer-arrow-callback': 'warn', // 使用箭头函数作为回调

    // ==================== Vue 特定规则（需 eslint-plugin-vue） ====================
    // 如需启用 Vue 规则，需安装 eslint-plugin-vue 并添加到 extends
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
  },
  overrides: [
    // Vue 文件特定配置（需 @vue/eslint-config-vue）
    {
      files: ['*.vue'],
      parser: 'vue-eslint-parser',
      extends: 'plugin:vue/vue3-recommended'
    }
  ]
}
