import Link from "next/link";
import { TitleSettingsButton } from "@/components/ui/TitleSettingsButton";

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

        <nav className="title-menu" aria-label="Main Menu">
          <Link href="/bureau" className="rpg-img-btn" aria-label="Enter the Bureau">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/button_new_game.png"
              alt=""
              className="rpg-img-btn-art pixel-art"
            />
            <span className="rpg-img-btn-label">ENTER BUREAU</span>
          </Link>

          <Link
            href="/bureau#central-authority-heading"
            className="rpg-img-btn"
            aria-label="Open Central Inspection Authority"
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/button_continue.png"
              alt=""
              className="rpg-img-btn-art pixel-art"
            />
            <span className="rpg-img-btn-label">CASE DOSSIERS</span>
          </Link>

          <Link
            href="/bureau#bulbul-inspector-heading"
            className="rpg-img-btn"
            aria-label="Open Division Registry"
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/button_credits.png"
              alt=""
              className="rpg-img-btn-art pixel-art"
            />
            <span className="rpg-img-btn-label">DIVISIONS</span>
          </Link>

          <TitleSettingsButton />
        </nav>

        <div className="title-footer-badges">
          <div className="title-badge-chip">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/badge_pass.png"
              alt=""
              className="title-badge-icon pixel-art"
            />
            <span>10 / 11 Sarvam Products Live</span>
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
