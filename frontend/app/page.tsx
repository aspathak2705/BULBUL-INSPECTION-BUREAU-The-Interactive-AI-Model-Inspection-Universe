import { TitleMenu } from "@/components/ui/TitleMenu";

export default function LandingPage() {
  return (
    <main className="title-screen">
      {/* Full-bleed handcrafted Japanese shrine pixel-art background */}
      <div className="title-screen-overlay" />
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/assets/ui/title_ambient.png"
        alt=""
        className="title-ambient pixel-art"
        aria-hidden="true"
      />

      <div className="title-screen-content">
        <div className="title-crest-wrap">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/title_emblem.png"
            alt="Sarvam AI Inspection Bureau Emblem"
            className="title-emblem pixel-art"
          />
        </div>

        <h1 className="title-heading">SARVAM AI INSPECTION BUREAU</h1>
        <p className="title-tagline">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/icon_sparkle.png" alt="" className="inline-pixel-icon pixel-art" />
          Every Model Has a Case. Every Case Deserves an Inspection.
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/icon_sparkle.png" alt="" className="inline-pixel-icon pixel-art" />
        </p>

        <TitleMenu />

        <div className="title-footer-badges">
          <div className="title-badge-chip">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/badge_pass.png"
              alt=""
              className="title-badge-icon pixel-art"
            />
            <span>10 Sarvam Products Integrated</span>
          </div>
          <div className="title-badge-chip">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/icon_mic.png"
              alt=""
              className="title-badge-icon pixel-art"
            />
            <span>10 Indian Languages</span>
          </div>
          <div className="title-badge-chip">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/portraits/chief_inspector.png"
              alt=""
              className="title-badge-icon pixel-art"
            />
            <span>Chief AI Inspector · Phaser 3</span>
          </div>
        </div>
      </div>

      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/assets/ui/mascot_cat.png"
        alt="Bureau Mascot"
        className="title-mascot pixel-art"
      />
    </main>
  );
}
