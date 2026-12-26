"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { TitleSettingsButton } from "@/components/ui/TitleSettingsButton";

export function TitleMenu() {
  const router = useRouter();
  const [loadingMsg, setLoadingMsg] = useState<string | null>(null);

  function go(href: string, message: string) {
    if (loadingMsg) return;
    setLoadingMsg(message);
    router.push(href);
  }

  return (
    <>
      <nav className="title-menu" aria-label="Main Menu">
        <button
          type="button"
          className="rpg-img-btn rpg-btn-reset"
          onClick={() => go("/bureau", "Entering the Sarvam AI Inspection Bureau...")}
          aria-label="Enter the Bureau"
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/button_new_game.png" alt="" className="rpg-img-btn-art pixel-art" />
          <span className="rpg-img-btn-label">ENTER BUREAU</span>
        </button>

        <button
          type="button"
          className="rpg-img-btn rpg-btn-reset"
          onClick={() => go("/bureau#central-authority-heading", "Opening Case Dossiers...")}
          aria-label="Open Central Inspection Authority"
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/button_continue.png" alt="" className="rpg-img-btn-art pixel-art" />
          <span className="rpg-img-btn-label">CASE DOSSIERS</span>
        </button>

        <button
          type="button"
          className="rpg-img-btn rpg-btn-reset"
          onClick={() => go("/bureau#bulbul-inspector-heading", "Loading Divisions...")}
          aria-label="Open Division Registry"
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/ui/button_credits.png" alt="" className="rpg-img-btn-art pixel-art" />
          <span className="rpg-img-btn-label">DIVISIONS</span>
        </button>

        <TitleSettingsButton />
      </nav>

      {loadingMsg && (
        <div className="title-loading-overlay" role="status" aria-live="polite">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/title_emblem.png"
            alt=""
            className="title-loading-emblem pixel-art"
          />
          <p className="title-loading-text">{loadingMsg}</p>
          <div className="title-loading-bar">
            <div className="title-loading-bar-fill" />
          </div>
        </div>
      )}
    </>
  );
}
