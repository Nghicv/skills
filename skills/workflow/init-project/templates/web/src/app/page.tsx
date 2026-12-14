import Link from "next/link"

export default function HomePage() {
  return (
    <main>
      <h1>__APP_NAME__</h1>
      <Link href="/notes">Notes</Link>
    </main>
  )
}
