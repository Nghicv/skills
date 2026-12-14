import comments from "@eslint-community/eslint-plugin-eslint-comments/configs"
import { defineConfig, globalIgnores } from "eslint/config"
import boundaries from "eslint-plugin-boundaries"
import tseslint from "typescript-eslint"

export default defineConfig([
  globalIgnores([".next/**", "next-env.d.ts", "playwright-report/**", "test-results/**"]),
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: { parser: tseslint.parser },
    linterOptions: { reportUnusedDisableDirectives: "error" },
    plugins: { "@typescript-eslint": tseslint.plugin },
    rules: {
      "@typescript-eslint/ban-ts-comment": [
        "error",
        { "ts-expect-error": "allow-with-description", "ts-ignore": true, "ts-nocheck": true },
      ],
      "max-lines": ["error", { max: 400, skipBlankLines: true }],
      "max-lines-per-function": ["error", { max: 60, skipBlankLines: true }],
      "max-params": ["error", 7],
    },
  },
  comments.recommended,
  {
    rules: {
      "@eslint-community/eslint-comments/require-description": "error",
    },
  },
  {
    files: ["src/**/*.{ts,tsx}"],
    plugins: { boundaries },
    settings: {
      "import/resolver": { typescript: { project: "./tsconfig.json" } },
      "boundaries/elements": [
        { type: "app", pattern: "src/app/**" },
        { type: "feature", pattern: "src/features/*", capture: ["name"] },
        { type: "shared", pattern: "src/shared/**" },
      ],
    },
    rules: {
      "boundaries/dependencies": [
        "error",
        {
          default: "disallow",
          policies: [
            {
              from: { element: { type: "app" } },
              allow: [
                { to: { element: { type: "app" } } },
                { to: { element: { type: "feature", fileInternalPath: "index.ts" } } },
                { to: { element: { type: "shared" } } },
              ],
            },
            {
              from: { element: { type: "feature" } },
              allow: [
                {
                  to: {
                    element: { type: "feature", captured: { name: "{{ from.element.captured.name }}" } },
                  },
                },
                { to: { element: { type: "feature", fileInternalPath: "index.ts" } } },
                { to: { element: { type: "shared" } } },
              ],
            },
            { from: { element: { type: "shared" } }, allow: [{ to: { element: { type: "shared" } } }] },
          ],
        },
      ],
    },
  },
])
