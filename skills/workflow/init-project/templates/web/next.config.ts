import type { NextConfig } from "next"

const config: NextConfig = {
  transpilePackages: ["@__APP_SLUG__/shared"],
}

export default config
