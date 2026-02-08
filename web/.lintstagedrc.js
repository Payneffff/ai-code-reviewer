module.exports = {
  '*.vue': ['eslint --fix', 'git add'],
  '*.{js,jsx,ts,tsx}': ['eslint --fix', 'git add'],
  '*.{json,css,scss,md}': ['prettier --write', 'git add']
}
