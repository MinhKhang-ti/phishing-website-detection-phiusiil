import { mkdirSync, copyFileSync } from 'node:fs';
const fonts = 'node_modules/@fontsource-variable/inter';
mkdirSync('public/fonts', { recursive: true });
for (const subset of ['latin', 'vietnamese']) {
  const file = 'inter-' + subset + '-wght-normal.woff2';
  copyFileSync(fonts + '/files/' + file, 'public/fonts/' + file);
}
copyFileSync(fonts + '/LICENSE', 'public/fonts/LICENSE');
