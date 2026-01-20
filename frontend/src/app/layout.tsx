export const metadata = {
  title: 'LeakageAudit - Vendor Overbilling Detection',
  description: 'Production-ready SaaS for detecting vendor overbilling',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
