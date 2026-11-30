import path from 'node:path';
import { fileURLToPath } from 'node:url';

import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

const root = path.dirname(fileURLToPath(import.meta.url));

// Next's tsconfig keeps "jsx": "preserve" for the Next compiler. Vitest still
// has to compile those components, so the React plugin turns JSX into the
// automatic runtime before the test runner parses the file. The @ alias matches
// Next's tsconfig paths so page tests can load the shell.
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(root, 'src'),
    },
  },
  test: {
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
  },
});
