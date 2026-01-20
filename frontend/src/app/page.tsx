export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="max-w-5xl w-full text-center">
        <h1 className="text-6xl font-bold mb-6">
          LeakageAudit
        </h1>
        <p className="text-2xl text-gray-600 mb-8">
          Vendor Overbilling Detection Platform
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-12">
          <div className="p-6 border rounded-lg">
            <h2 className="text-xl font-bold mb-2">Automated Audits</h2>
            <p>6 detection rules scanning for overbilling</p>
          </div>
          <div className="p-6 border rounded-lg">
            <h2 className="text-xl font-bold mb-2">Evidence-Based</h2>
            <p>Complete calculations and contract references</p>
          </div>
          <div className="p-6 border rounded-lg">
            <h2 className="text-xl font-bold mb-2">CFO-Ready</h2>
            <p>Verified savings and dispute packets</p>
          </div>
        </div>
        <div className="mt-12">
          <a
            href="http://localhost:8000/docs"
            className="bg-blue-600 text-white px-8 py-3 rounded-lg text-lg font-semibold hover:bg-blue-700"
            target="_blank"
            rel="noopener noreferrer"
          >
            View API Documentation
          </a>
        </div>
      </div>
    </main>
  )
}
