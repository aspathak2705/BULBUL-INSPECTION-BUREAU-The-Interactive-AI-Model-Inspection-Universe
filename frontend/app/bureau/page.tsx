import Link from "next/link";
import { PhaserGame } from "@/components/game/PhaserGame";
import { BulbulInspector } from "@/components/inspection/BulbulInspector";

export default function BureauPage() {
  return (
    <main className="bureau-shell">
      <header className="topbar">
        <div>
          <p className="pixel-label">SARVAM AI INSPECTION BUREAU</p>
          <h1 className="topbar-title">Day 1 Verification Workspace</h1>
        </div>
        <Link href="/" className="btn-secondary">
          Back to Boot Screen
        </Link>
      </header>

      <PhaserGame />
      <BulbulInspector />
    </main>
  );
}
