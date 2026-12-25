import Link from "next/link";
import { PhaserGame } from "@/components/game/PhaserGame";
import { BureauWorkspace } from "@/components/inspection/BureauWorkspace";

export default function BureauPage() {
  return (
    <main className="bureau-shell">
      <header className="topbar">
        <div>
          <p className="pixel-label">SARVAM AI INSPECTION BUREAU</p>
          <h1 className="topbar-title">Day 2 Multi-Product Inspection Workspace</h1>
        </div>
        <Link href="/" className="btn-secondary">
          Back to Boot Screen
        </Link>
      </header>

      <PhaserGame />
      <BureauWorkspace />
    </main>
  );
}
