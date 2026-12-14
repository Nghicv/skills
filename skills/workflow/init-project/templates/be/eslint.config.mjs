import comments from "@eslint-community/eslint-plugin-eslint-comments/configs"
import { defineConfig, globalIgnores } from "eslint/config"
import boundaries from "eslint-plugin-boundaries"
import tseslint from "typescript-eslint"

const drizzle = {
  group: ["drizzle-orm", "drizzle-orm/*"],
  message: "Drizzle belongs in repository.ts, table.ts and src/core/database.ts only.",
}
const hono = { group: ["hono", "hono/*"], message: "Services are plain functions; HTTP stays in routes.ts." }
const storage = {
  group: ["**/repository", "**/table"],
  message: "Routes call services from c.var.services, never storage.",
}

export default defineConfig([
  globalIgnores([".wrangler/**", "worker-configuration.d.ts"]),
  {
    files: ["**/*.ts"],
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
    files: ["src/**/*.ts"],
    ignores: ["src/modules/*/repository.ts", "src/modules/*/table.ts", "src/core/database.ts"],
    rules: { "no-restricted-imports": ["error", { patterns: [drizzle] }] },
  },
  {
    files: ["src/modules/*/service.ts"],
    rules: { "no-restricted-imports": ["error", { patterns: [drizzle, hono] }] },
  },
  {
    files: ["src/modules/*/routes.ts"],
    rules: { "no-restricted-imports": ["error", { patterns: [drizzle, storage] }] },
  },
  {
    files: ["src/**/*.ts"],
    plugins: { boundaries },
    settings: {
      "import/resolver": { typescript: { project: "./tsconfig.json" } },
      "boundaries/elements": [
        { type: "core", pattern: "src/core/**" },
        { type: "db", pattern: "src/db/**" },
        { type: "module", pattern: "src/modules/*", capture: ["name"] },
        { type: "testing", pattern: "src/testing/**" },
      ],
    },
    rules: {
      "boundaries/dependencies": [
        "error",
        {
          default: "disallow",
          policies: [
            {
              from: { element: { type: "core" } },
              allow: [{ to: { element: { types: ["core", "db"] } } }],
            },
            {
              from: { element: { type: "db" } },
              allow: [{ to: { element: { type: "module" }, file: { path: "src/modules/*/table.ts" } } }],
            },
            {
              from: { element: { type: "module" } },
              allow: [
                {
                  to: { element: { type: "module", captured: { name: "{{ from.element.captured.name }}" } } },
                },
                { to: { element: { type: "core" } } },
              ],
            },
            {
              from: { element: { type: "module" }, file: { path: "**/*.test.ts" } },
              allow: [{ to: { element: { type: "testing" } } }],
            },
            {
              from: { element: { type: "testing" } },
              allow: [{ to: { element: { types: ["core", "module", "testing"] } } }],
            },
          ],
        },
      ],
    },
  },
])
