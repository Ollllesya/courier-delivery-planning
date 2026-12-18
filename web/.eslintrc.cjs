module.exports = {
  root: true,
  env: { browser: true, es2022: true, node: true },
  parserOptions: { ecmaVersion: 'latest', sourceType: 'module', ecmaFeatures: { jsx: true } },
  settings: { react: { version: '18.2' } },
  extends: [
    'eslint:recommended',
    'plugin:react/recommended',
    'plugin:react/jsx-runtime',
    'plugin:react-hooks/recommended',
    'prettier',
  ],
  plugins: ['react-refresh'],
  ignorePatterns: ['dist', 'node_modules', '.eslintrc.cjs'],
  rules: {
    'react/prop-types': 'off',
    'no-console': 'error',
    eqeqeq: 'error',
    'no-var': 'error',
    'no-empty': ['error', { allowEmptyCatch: true }],
    'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
  },
  overrides: [
    {
      files: ['src/shared/lib/logger.js', 'src/test/setup.js'],
      rules: { 'no-console': 'off' },
    },
    {
      files: ['src/shared/map/GoogleMapCanvas.jsx', 'src/shared/map/sharedMap.js'],
      globals: { google: 'readonly' },
    },
    {
      files: ['**/*.test.{js,jsx}', 'src/test/**'],
      env: { jest: true },
      globals: { vi: 'readonly' },
    },
  ],
};
