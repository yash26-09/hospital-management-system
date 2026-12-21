// ESLint flat config, run with the plain ESLint CLI (`npm run lint`).
// Replaces .eslintrc.json + `next lint`, which Next.js 16 removes. Same rules
// as before: Next's core-web-vitals and TypeScript presets.
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

import { FlatCompat } from "@eslint/eslintrc";

const compat = new FlatCompat({ baseDirectory: dirname(fileURLToPath(import.meta.url)) });

const config = [
  { ignores: [".next/**", "out/**", "node_modules/**", "next-env.d.ts"] },
  ...compat.extends("next/core-web-vitals", "next/typescript"),
];

export default config;
