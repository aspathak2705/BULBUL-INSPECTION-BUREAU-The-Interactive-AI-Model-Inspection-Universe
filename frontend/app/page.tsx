import Link from "next/link";

export default function LandingPage() {
  return (
    <main className="boot-shell">
      <div className="boot-card">
        <p className="pixel-label">Day 1 Foundation · Build v0.1</p>
        <h1 className="hero-title">SARVAM AI INSPECTION BUREAU</h1>
        <p className="hero-tagline">
          Every Model Has a Case. Every Case Deserves an Inspection.
        </p>

        <Link href="/bureau" className="btn-primary">
          Enter the Bureau
        </Link>

        <div className="hero-meta">
          <span>Flagship Division: Bulbul V4 Pro</span>
          <span>Engine: Phaser 3</span>
          <span>Backend: FastAPI + SQLite</span>
        </div>
      </div>
    </main>
  );
}
