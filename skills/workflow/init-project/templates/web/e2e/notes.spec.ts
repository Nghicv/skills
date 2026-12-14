import { expect, test } from "@playwright/test"

test("adds a note and shows it in the list", async ({ page }) => {
  await page.goto("/notes")

  await page.getByLabel("New note").fill("Buy milk")
  await page.getByRole("button", { name: "Add" }).click()

  await expect(page.getByText("Buy milk")).toBeVisible()
})
