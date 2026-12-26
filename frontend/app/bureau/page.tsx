import Link from "next/link";
import { PhaserGame } from "@/components/game/PhaserGame";
import { BureauWorkspace } from "@/components/inspection/BureauWorkspace";

export default function BureauPage() {
  return (
    <main className="bureau-shell bureau-shell-rpg">
      <div className="bureau-bg-veil" aria-hidden="true" />

      <div className="bureau-content-wrap">
        <header className="topbar bureau-topbar-rpg">
          <div className="bureau-brand">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/title_emblem.png"
              alt=""
              className="bureau-brand-emblem pixel-art"
            />
            <div>
              <p className="pixel-label">SARVAM AI INSPECTION BUREAU</p>
              <h1 className="topbar-title">Chief Inspector Command Bureau</h1>
            </div>
          </div>

          <div className="bureau-topbar-actions">
            <div className="bureau-inspector-chip">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/portraits/chief_inspector.png"
                alt=""
                className="bureau-chip-avatar pixel-art"
              />
              <span>Chief AI Inspector</span>
            </div>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/mascot_cat.png"
              alt=""
              className="bureau-topbar-cat pixel-art"
            />
            <Link href="/" className="btn-secondary">
              Title Screen
            </Link>
          </div>
        </header>

        <div className="bureau-split">
          <aside className="bureau-sidebar" aria-label="Inspection Console">
            <BureauWorkspace />
          </aside>
          <section className="bureau-stage" aria-label="Live Bureau World">
            <PhaserGame />
          </section>
        </div>
      </div>
    </main>
  );
}
