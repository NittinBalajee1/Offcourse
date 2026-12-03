import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

// Current Vite needs Node 20.19+ / 22.12+. Do not modify the user's global Node.
const [major, minor] = process.versions.node.split('.').map(Number);
const supported = major >= 24 || (major === 22 && minor >= 12) || (major === 20 && minor >= 19);
const bundled =
  'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1111-570-0_26.1111.570.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe';
const runtime = supported
  ? process.execPath
  : process.env.DECEPTION_NODE_PATH || (existsSync(bundled) ? bundled : null);
if (!runtime) {
  console.error(
    'Please use Node 22.12+ or 24+, or set DECEPTION_NODE_PATH to a compatible Node executable.',
  );
  process.exit(1);
}
const env = {
  ...process.env,
  PATH: `${dirname(runtime)}${process.platform === 'win32' ? ';' : ':'}${process.env.PATH}`,
  NODE_OPTIONS: process.env.NODE_OPTIONS || '--max-old-space-size=768',
};
const tasks = {
  dev: [['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--strictPort']],
  preview: [
    [
      'node_modules/vite/bin/vite.js',
      'preview',
      '--host',
      '127.0.0.1',
      '--port',
      '4173',
      '--strictPort',
    ],
  ],
  typecheck: [['node_modules/typescript/bin/tsc', '--noEmit']],
  lint: [['node_modules/eslint/bin/eslint.js', '.']],
  test: [['--import', 'tsx', '--test', 'src/data/mock.test.ts', 'src/lib/storage.test.ts']],
  build: [
    ['node_modules/typescript/bin/tsc', '--noEmit'],
    ['node_modules/vite/bin/vite.js', 'build'],
  ],
};
const task = process.argv[2];
const commands = tasks[task];
if (!commands) {
  console.error(`Unknown task: ${task}`);
  process.exit(1);
}
for (const [entry, ...args] of commands) {
  const result = spawnSync(runtime, [entry.startsWith('--') ? entry : resolve(entry), ...args], {
    stdio: 'inherit',
    env,
  });
  if (result.error) {
    console.error(result.error.message);
    process.exit(1);
  }
  if (result.status !== 0) process.exit(result.status || 1);
}
