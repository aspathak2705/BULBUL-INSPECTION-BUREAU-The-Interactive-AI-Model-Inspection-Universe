# SARVAM AI INSPECTION BUREAU

## Game Design Document (`design.md`)

**Product:** SARVAM AI INSPECTION BUREAU\
**Tagline:** Every Model Has a Case. Every Case Deserves an Inspection.\
**Genre:** 2D top-down adventure / exploration / light simulation\
**Visual direction:** Japanese-inspired pixel-art office RPG\
**Primary platform:** Web\
**Game technology:** Phaser 3 + TypeScript inside Next.js\
**Backend:** FastAPI\
**Document status:** Visual and gameplay direction locked for
implementation

------------------------------------------------------------------------

## 1. Vision

Create a fully playable 2D pixel-art adventure in which the player
becomes the Chief AI Inspector at a Japanese-inspired model inspection
institution.

The Bureau is not a static dashboard disguised as a game. It is a
believable workplace with a daily rhythm: inspectors walk between
departments, staff members work at desks, researchers listen to
generated audio, department heads review case files, and the player
explores the building to investigate AI models.

The player must be able to: - Start a new game from a proper title
screen. - Meet and understand the main character. - Learn the controls
through an in-game tutorial. - Enter and explore the Bureau. - Meet
living NPC staff members. - Speak with department heads. - Register and
investigate model cases. - Collect evidence and review findings. - Reach
the Central Inspection Authority and produce a final verdict.

The game world should feel warm, thoughtful, slightly mysterious,
distinctly Japanese in its architectural language, and technically
credible.

## 2. Creative direction

### 2.1 The intended atmosphere

Use a blend of: - Contemporary Japanese office architecture. -
Traditional Japanese interior details. - Cozy, lived-in pixel-art
adventure environments. - A quiet research-institute atmosphere. - Warm
cinematic lighting and natural greenery.

The setting is a fictional Japanese-inspired institution. Avoid turning
it into a stereotypical theme park or mixing unrelated cultural motifs.
Japanese references should feel intentional and restrained.

### 2.2 Visual reference interpretation

The four user-provided images establish the visual foundation:

1.  **Wide Japanese office reference:** warm daylight, large windows,
    lanterns, detailed desks, computers, office equipment and a lived-in
    workspace.
2.  **Wooden interior reference:** dark timber, shoji-like window grids,
    bookshelves, garden greenery, warm lamps and strong depth.
3.  **Top-down office reference:** readable room composition, clear
    walkable floor, furniture arranged around movement paths, plants,
    desks and shelves.
4.  **Pixel typography reference:** bold geometric pixel lettering with
    a strong arcade/game identity.

Do not copy the images literally. Use them as art-direction references
and create a coherent original Bureau.

### 2.3 Additional visual research

Use these as further moodboard and asset research starting points:

-   Pinterest --- [Top-down pixel-art character
    sprites](https://www.pinterest.com/search/pins/?q=top%20down%20pixel%20art%20character%20sprite)
-   Pinterest --- [Pixel-art walk-cycle
    references](https://www.pinterest.com/search/pins/?q=pixel%20art%20walk%20cycle)
-   Pinterest --- [Japanese pixel-art
    interiors](https://www.pinterest.com/search/pins/?q=japanese%20pixel%20art%20interior)
-   Pinterest --- [Pixel-art RPG office
    environments](https://www.pinterest.com/search/pins/?q=pixel%20art%20rpg%20office%20environment)
-   [The Japan Collection: Office
    Interior](https://guttykreum.itch.io/japanese-office-interior-game-assets)
    --- relevant Japanese office tile and prop reference.
-   [Office Pixel Art --- Imersa
    Studios](https://imersastudios.itch.io/office-pixel-art) --- useful
    reference for modular rooms, consistent 3/4 top-down perspective and
    animated office workers.
-   [Pixel Office 32x32](https://masalimov-ilnur.itch.io/pixel-office)
    --- useful reference for top-down office props and animated staff.
-   [Shoji Room Environment
    Kit](https://sorahn.itch.io/shoji-room-game-environment-kit) ---
    useful reference for traditional Japanese interior props.

These are references, not approved assets. Check each asset's licence
before using it. Do not download, copy or redistribute Pinterest artwork
as game assets without permission.

------------------------------------------------------------------------

## 3. Camera, perspective and pixel-art rules

### 3.1 Camera

Use a top-down 3/4 RPG perspective, similar to classic exploration
games. The camera should show enough floor for movement while preserving
the depth of furniture and walls.

-   Player movement is in four directions: up, down, left and right.
-   Use depth sorting based on the character's foot position.
-   Objects in front of the character should correctly appear in front
    of them.
-   Walls and large furniture should not obscure navigation cues.
-   Keep the camera stable during normal exploration.
-   Use smooth camera follow with restrained easing; do not make it
    float or lag.

### 3.2 Grid and resolution

Adopt a consistent tile grid. Recommended starting point: - 32 × 32
logical tile grid for environment construction. - Character sprite cell
around 32 × 48 or 48 × 48 where needed for readable silhouettes. -
Render at a fixed low internal resolution and scale with
nearest-neighbour filtering. - Preserve crisp pixel edges. Never apply
blur, bilinear smoothing or fractional sprite scaling. - Use integer
scaling where practical.

The exact internal resolution should be validated against the browser
viewport and actual sprite assets before all maps are authored.

### 3.3 Pixel consistency

Every asset must follow the same: - Pixel density. - Outline
thickness. - Lighting direction. - Shadow language. - Perspective. -
Palette family. - Ground anchor convention.

Do not combine high-resolution painterly backgrounds with tiny 16-bit
sprites unless they are deliberately redrawn to match. The result must
look like one game, not a collage.

------------------------------------------------------------------------

## 4. Art direction and palette

### 4.1 Core palette

Use a restrained Japanese-inspired palette:

  Role               Direction
  ------------------ -------------------------------------------
  Main wood          Warm cedar, walnut and dark timber
  Paper and walls    Rice-paper ivory, warm cream
  Shoji frames       Muted brown and charcoal
  Floors             Honey wood, tatami beige and muted stone
  Garden             Moss green, bamboo green and deep foliage
  Accent red         Restrained vermilion
  Accent gold        Antique brass and warm lantern light
  Night atmosphere   Indigo, plum and deep brown
  UI                 Dark ink, parchment and muted gold

Avoid excessive neon. This is a calm research institution, not a
cyberpunk nightclub.

### 4.2 Lighting and atmosphere

-   Daytime scenes should have warm sunlight entering through large
    windows.
-   Use soft, pixelated light patches on floors.
-   Exterior gardens can show subtle leaf movement.
-   Lanterns can have a very restrained flicker.
-   Night scenes may use warm desk lamps against indigo exterior light.
-   Use ambient animation sparingly so the game remains readable.

### 4.3 Japanese architectural language

Use selected elements: - Shoji-inspired window grids. - Timber beams and
wooden flooring. - Engawa-style transition spaces where appropriate. -
Small interior gardens and bonsai. - Paper lanterns. - Noren-style
doorway curtains where appropriate. - Tatami-inspired meeting or quiet
rooms. - Minimal Japanese signage and restrained decorative art.

The Bureau remains a modern technology research institution. Blend
traditional architectural references with modern computers, audio
equipment, server racks, testing terminals and office furniture.

------------------------------------------------------------------------

## 5. Typography and game UI

### 5.1 Display typography

The supplied typography image is the direction for the title
treatment: - Bold, blocky pixel display lettering. - Strong uppercase
forms. - Clear spacing and readable letter shapes. - Use for title
screen, chapter headings, case numbers and major labels.

The reference appears to show a font called **Raw Pixel**. Treat it as a
visual reference only until its exact font file and licence are
verified. Do not assume the image itself grants font usage rights.

### 5.2 Supporting typography

Use a more readable pixel-compatible or clean sans-serif font for: -
Dialogue. - Long descriptions. - Case details. - Settings. -
Accessibility options.

Do not use the decorative display font for paragraphs.

### 5.3 UI language

UI should feel like an in-world Japanese research bureau: -
Parchment-like case cards. - Dark ink panels. - Thin brass/gold
dividers. - Small pixel icons. - Restrained vermilion highlights for
alerts. - Clear button focus states and keyboard navigation.

Do not cover the game world with a permanent dashboard. HUD elements
should be compact and appear when useful.

------------------------------------------------------------------------

## 6. Opening experience: the game must start properly

The first session should be a directed introduction, not an immediate
drop into an unexplained room.

### Screen 1 --- Title screen

**Visual:** Exterior or interior view of the Bureau at dusk, warm
windows glowing, subtle garden movement, lantern light and a quiet
atmospheric soundtrack.

**Title:** SARVAM AI INSPECTION BUREAU\
**Subtitle:** Every Model Has a Case. Every Case Deserves an Inspection.

Menu: - New Game - Continue (only if a saved game exists) - Settings -
Credits

Interactions: - Keyboard navigation. - Enter to confirm. - Clear
selected-state animation. - Settings include volume, text speed, screen
scale and controls.

### Screen 2 --- Opening narrative

Show a short sequence of illustrated/pixel-art panels or a lightly
animated scene.

Narrative premise: \> As AI systems become part of everyday life, their
capabilities must be understood---not merely demonstrated. Somewhere
behind a quiet Japanese research campus, a specialised institution
investigates how AI models behave, where they excel, and where they
fail.

A sealed model case arrives at the Bureau. The institution is preparing
to appoint a new Chief AI Inspector.

Keep the opening concise. The player should reach the character
introduction quickly.

### Screen 3 --- Main character introduction

Introduce the player character as the newly appointed **Chief AI
Inspector**.

The player character should be: - Visually distinct from NPC staff. -
Recognisable from the top-down view. - Dressed in a modern
inspector/researcher outfit with a subtle Japanese-inspired design
influence. - Equipped with a case notebook, ID badge or inspection
satchel.

Character selection should be simple if included. Do not let
customisation delay the five-day build. A single polished protagonist is
acceptable for the first release.

Intro dialogue: \> "Welcome to the Bureau. Your role is not to decide
whether a model is impressive. Your role is to discover what the
evidence actually says."

### Screen 4 --- Controls tutorial

Teach controls through short, contextual prompts:

  Input               Action
  ------------------- --------------------
  WASD / Arrow keys   Move
  E / Enter           Interact
  Shift               Run
  Esc                 Pause
  I                   Evidence inventory
  M                   Bureau map

Tutorial sequence: 1. Move around the arrival area. 2. Walk to the
reception desk. 3. Interact with the receptionist. 4. Collect the Chief
Inspector ID. 5. Walk to the first terminal. 6. Open the first case
briefing.

Do not show every control at once. Introduce controls when they become
relevant.

### Screen 5 --- Arrival at the Bureau

The protagonist enters the main building. The camera reveals the office
and its staff.

Important: the office must already be alive: - One employee walks across
the corridor. - A researcher is seated and typing. - Another staff
member carries a folder. - The receptionist looks up and greets the
player. - A department head is visible through an office doorway. -
Ambient details move subtly.

The player is welcomed and directed to the central reception area.

### Screen 6 --- First mission briefing

The receptionist introduces the Bureau structure and asks the player to
meet the Director or Chief Coordinator.

The Director explains: - What the Bureau does. - Why model inspection
matters. - How departments operate. - How evidence is collected. - How
the player receives and closes cases.

The first case should be a guided Bulbul V4 Pro inspection.

After this briefing, the player gains free exploration.

------------------------------------------------------------------------

## 7. Main character and NPC system

### 7.1 Player character

The player is the Chief AI Inspector.

Required animations: - Idle down, up, left and right. - Walk down, up,
left and right. - Run down, up, left and right if feasible. -
Interact/inspect animation. - Optional seated or reading pose for story
moments.

A four-direction walk cycle should be the minimum viable animation set.
Prefer 4--6 frames per direction if the sprite style supports it.

### 7.2 Living staff

NPCs must not be static decorative sprites. They should have simple
autonomous behaviours.

Examples: - Walk between two or more assigned points. - Sit at desks and
type. - Stand up and walk to a printer or shelf. - Carry folders between
rooms. - Talk to another NPC. - Read a noticeboard. - Pause near
windows. - Turn toward the player when approached. - Return to their
work after dialogue.

NPCs should use bounded, deterministic behaviour rather than complex
simulation.

### 7.3 NPC behaviour states

Use a small state machine:

-   `IDLE`
-   `WORKING`
-   `WALKING_TO_TARGET`
-   `TALKING`
-   `READING`
-   `CARRYING`
-   `REACTING_TO_PLAYER`

Each NPC has: - Unique ID. - Name and role. - Assigned department. -
Home position. - Allowed patrol points. - Current behaviour state. -
Dialogue set. - Interaction range. - Animation state.

NPC movement must avoid walls, desks and other blocking objects. Use
navigation waypoints or a simple walkable grid. Avoid NPCs wandering
randomly through furniture.

### 7.4 Ambient life rules

-   NPCs should not all move at the same time.
-   Use staggered schedules and idle pauses.
-   Avoid staff walking through the player.
-   Avoid NPCs blocking important terminals or doorways.
-   The player must always be able to reach the department head.
-   Important NPCs should have clear visual identifiers.

For the first build, use a small number of high-quality NPCs rather than
dozens of unfinished ones.

------------------------------------------------------------------------

## 8. Bureau building layout

The building should be one connected, navigable institution with a clear
central hub.

### 8.1 Reception and central atrium

Purpose: - First arrival. - Tutorial. - Staff greeting. - Case
registration. - Main directory and map.

Visuals: - Wooden reception counter. - Shoji-inspired windows. - Bureau
emblem. - Indoor plants. - Waiting bench. - Noticeboard. - Warm hanging
lanterns. - Elevator or corridor access to departments.

NPCs: - Receptionist. - Administrative assistant. - Visiting researcher.

### 8.2 Central operations room

Purpose: - Case assignment. - Investigation overview. - Bureau
Orchestrator. - Case status and evidence routing.

Visuals: - Large central desk. - Case boards. - Monitors. - Wall
display. - Filing cabinets. - Staff working in pairs.

NPC: - Operations Coordinator / Bureau Director.

### 8.3 Bulbul V4 Pro Inspection Division

This is the flagship department for the hackathon.

Visuals: - Acoustic testing booths. - Headphones. - Microphones. - Audio
workstations. - Speaker comparison terminals. - Sound-isolated room
panels. - Audio waveform monitors.

Department head: - **Director of Voice Inspection** --- oversees the six
voice departments.

### 8.4 Six voice departments

Each department should have its own room identity, terminal and
department head.

#### A. Bulbul Breaker

Purpose: controlled difficult-input and edge-case testing.

Room: - Stress-test workstations. - Test prompt boards. - Case wall with
reproducible test IDs.

Department head: - Adversarial Voice Testing Lead.

#### B. EmotionOS

Purpose: inspect emotion expression and perceived emotional
appropriateness.

Room: - Listening booths. - Headphones. - Emotion review cards. - Human
evaluation desk.

Department head: - Emotion Research Lead.

#### C. Voice Passport

Purpose: compare perceived voice and speaking-style consistency across
supported languages.

Room: - Multilingual listening stations. - Language maps. - Voice
comparison terminals.

Department head: - Multilingual Voice Lead.

#### D. Prosody Studio

Purpose: inspect pace, pitch, loudness, pauses and rhythm.

Room: - Audio waveform displays. - Recording equipment. - Listening
desk.

Department head: - Prosody Research Lead.

#### E. PronounceIQ

Purpose: inspect text fidelity and pronunciation of names, numbers,
brands and technical terms.

Room: - Dictionary shelves. - Pronunciation test terminal. - Name and
terminology boards.

Department head: - Pronunciation Research Lead.

#### F. Voice Chaos Lab

Purpose: bounded repeated generation, latency, failures, audio integrity
and repeatability.

Room: - Monitoring screens. - Test queue. - Controlled experiment
station.

Department head: - Reliability Testing Lead.

### 8.5 Other divisions --- future-ready, not necessarily fully built

The Bureau architecture may later include: - Speech Recognition / Signal
Analysis. - Language Intelligence. - Translation / Multilingual
Intelligence.

Do not build empty rooms just to imply that unsupported capabilities
already work. The first release should show only operational
integrations and clearly label planned departments.

### 8.6 Central Inspection Authority

Purpose: - Review completed department reports. - Check missing or
conflicting evidence. - Consolidate findings. - Issue the final
inspection dossier.

Visuals: - Formal review room. - Long wooden table. - Evidence
display. - Filing cabinets. - Bureau seal. - Director and reviewers.

The final report should be evidence-backed. The game must not invent
test results.

------------------------------------------------------------------------

## 9. Department heads and character interactions

Each department head is a meaningful character, not merely a button.

When the player approaches: 1. NPC turns toward the player. 2. An
interaction prompt appears. 3. Pressing E opens dialogue. 4. Dialogue
explains the department's responsibility. 5. The department head offers
an inspection action. 6. The player confirms the action. 7. The in-world
terminal launches the real backend workflow. 8. Results return to the
game as evidence and case status.

Department head dialogue should be concise and useful. Avoid long
exposition.

Every department head should have: - Name. - Role. - Portrait or
dialogue sprite. - Distinct outfit or accessory. - Idle animation. -
Greeting dialogue. - Department explanation. - Case interaction
dialogue. - Result explanation. - Optional ambient lines.

------------------------------------------------------------------------

## 10. Core gameplay loop

The game loop is:

1.  Explore the Bureau.
2.  Speak with staff.
3.  Register or open a model case.
4.  Learn which departments apply.
5.  Visit relevant department heads.
6.  Run a real model inspection from an in-world terminal.
7.  Collect evidence.
8.  Review audio, transcripts, metrics and human ratings.
9.  Return to Central Operations.
10. Submit findings to the Central Inspection Authority.
11. Receive the final dossier and verdict.

Game mechanics should support the actual inspection workflow. Do not add
combat, crafting, arbitrary coins or unrelated RPG systems.

### 10.1 Case progression

Suggested states: - `SEALED` - `REGISTERED` - `IN_INVESTIGATION` -
`AWAITING_REVIEW` - `IN_REVIEW` - `COMPLETED` - `BLOCKED` -
`INCONCLUSIVE`

Only real backend state should determine the case status.

### 10.2 Evidence inventory

The player can open an evidence inventory containing: - Test case IDs. -
Original text input. - Model and configuration details. - Generated
audio references. - Request IDs and warnings. - Objective
measurements. - Human review records. - Department findings.

Evidence is not a collectible score item. It is a traceable record of
the investigation.

------------------------------------------------------------------------

## 11. Interaction design

### 11.1 World interactions

Interactable objects: - Reception desk. - Department doors. -
Department-head NPCs. - Testing terminals. - Evidence cabinets. - Case
boards. - Noticeboards. - Central Authority review table. - Bureau map.

Use clear interaction affordances: - Small `E` prompt. - Subtle
highlight or outline. - Short interaction animation. - Dialogue panel
anchored consistently.

### 11.2 Dialogue UI

-   Character name.
-   Optional small portrait.
-   Short dialogue lines.
-   Continue indicator.
-   Choices when necessary.
-   Keyboard and mouse support.

Keep the dialogue panel visually consistent with the parchment/ink/brass
UI language.

### 11.3 Pause and map

Pause menu: - Resume. - Controls. - Settings. - Return to title (with
confirmation).

Map: - Show discovered rooms. - Mark current position. - Mark active
case destinations. - Distinguish available, locked and future
departments. - Never reveal a feature as available if its backend
integration is not ready.

------------------------------------------------------------------------

## 12. Audio direction

Use original or properly licensed audio only.

Suggested ambience: - Soft office room tone. - Light rain or distant
garden ambience where appropriate. - Subtle footsteps on wood or tile. -
Paper and folder sounds. - Keyboard typing. - Door sliding/opening. -
Soft notification chime. - Low-key atmospheric music.

Keep sound effects quiet and non-intrusive. Model-generated voice
samples should be clearly separated from game ambience and should be
playable from the evidence interface.

------------------------------------------------------------------------

## 13. Technical implementation direction

### 13.1 Stack

-   Next.js + TypeScript: application shell, routing, menus and
    supporting UI.
-   Phaser 3: game world, tilemaps, player movement, NPCs, collisions,
    animations and camera.
-   FastAPI: authoritative inspection workflows and model API
    integration.
-   SQLite: cases, workflow state, tests, evidence metadata and human
    reviews.
-   Local artifact storage: audio and evidence files for the initial
    release.

### 13.2 Separation of responsibilities

Phaser owns: - Rendering. - Input. - Player and NPC movement. -
Collision. - Dialogue presentation. - In-world interaction. - Game scene
transitions.

FastAPI owns: - Case state. - Model API calls. - Test execution. -
Evidence persistence. - Results and report generation.

The game must never fabricate a successful test because an animation
completed. A terminal should show a loading state while the backend
works and then render the actual returned result.

### 13.3 Suggested game scenes

-   `BootScene`
-   `PreloadScene`
-   `TitleScene`
-   `IntroScene`
-   `CharacterIntroScene`
-   `TutorialScene`
-   `BureauScene`
-   `DepartmentScene` (if departments are separate maps)
-   `DialogueScene` or reusable dialogue overlay
-   `PauseScene`
-   `EvidenceScene`
-   `DossierScene`

Prefer a small number of reusable scenes and components. Do not create a
separate scene for every desk or NPC.

### 13.4 Suggested game modules

-   `PlayerController`
-   `NPCController`
-   `NPCBehaviour`
-   `InteractionSystem`
-   `DialogueManager`
-   `MapManager`
-   `CollisionManager`
-   `AnimationRegistry`
-   `GameStateStore`
-   `CaseTerminal`
-   `EvidenceInventory`
-   `AudioManager`
-   `SaveManager`

### 13.5 Data-driven content

Store NPC definitions, dialogue, department metadata, patrol paths and
interactable definitions as structured data. This allows adding staff
and rooms without duplicating code.

------------------------------------------------------------------------

## 14. Scope for the five-day hackathon build

The full vision is larger than five days. The implementation must
prioritise a polished, complete playable slice.

### Must ship

-   Proper title screen.
-   New Game flow.
-   Short story introduction.
-   Main character introduction.
-   Contextual controls tutorial.
-   One connected, polished Bureau map.
-   Japanese-inspired office environment.
-   Main character with four-direction movement and animation.
-   At least 5--7 visible staff NPCs.
-   At least 3 NPCs with simple autonomous movement or working
    animations.
-   Receptionist and Bureau Director interactions.
-   Six department areas represented in the map or clearly navigable
    hub.
-   At least the first three voice departments fully connected to real
    Bulbul workflows if time is constrained.
-   Real Bulbul V4 Pro generation and evidence storage.
-   Emotion Fade Investigation.
-   Evidence inventory.
-   Central Authority review flow.
-   Final evidence-backed dossier.

### Stretch goals

-   All six departments fully functional.
-   More NPC schedules and staff interactions.
-   Saaras integration.
-   Mayura / translation integration.
-   Cross-model workflow investigation.
-   Additional maps or floors.
-   Save/continue support.
-   More character customisation.

### Explicitly out of scope

-   Full 3D.
-   Combat or enemies.
-   Large open-world campus.
-   Complex NPC needs simulation.
-   Multiplayer.
-   Procedural map generation.
-   Unbounded background simulations.
-   Fake model results or simulated API success.
-   Empty departments presented as operational.

------------------------------------------------------------------------

## 15. Acceptance criteria

The game design is implemented successfully when:

### Opening and onboarding

-   [ ] The title screen appears before gameplay.
-   [ ] New Game starts a narrative introduction.
-   [ ] The main character is introduced.
-   [ ] The controls are taught through an interactive tutorial.
-   [ ] The player arrives at reception and can interact with the
    receptionist.

### Game world

-   [ ] The Bureau is a coherent Japanese-inspired pixel-art
    environment.
-   [ ] The player moves in four directions.
-   [ ] Collisions prevent walking through walls and furniture.
-   [ ] Depth sorting works correctly.
-   [ ] The camera follows the player cleanly.
-   [ ] At least 5--7 staff NPCs are visible.
-   [ ] At least 3 staff NPCs have meaningful movement or work
    animations.
-   [ ] NPCs do not walk through furniture or block critical routes.
-   [ ] Department heads can be approached and spoken to.

### Inspection workflow

-   [ ] The player can register or open a case.
-   [ ] A department terminal can trigger a real backend action.
-   [ ] Loading, success, blocked and inconclusive states are visually
    distinct.
-   [ ] Real evidence is stored and can be reviewed.
-   [ ] The final dossier is generated from stored evidence.

### Visual quality

-   [ ] Pixel edges remain crisp at all supported scales.
-   [ ] All sprites and tiles share consistent perspective and lighting.
-   [ ] UI typography remains readable.
-   [ ] The environment has enough open floor for exploration.
-   [ ] The game is not a static dashboard or slideshow.

------------------------------------------------------------------------

## 16. Implementation principles

1.  Build one coherent, beautiful playable environment before expanding
    the map.
2.  Prioritise the opening sequence; first impressions matter.
3.  Staff should appear to work even when the player is not interacting
    with them.
4.  Every department head must have a meaningful role in the inspection
    workflow.
5.  Use real model calls and real evidence only.
6.  Keep the game layer separate from backend authority.
7.  Use reusable NPC, dialogue and interaction systems.
8.  Prefer a few polished animations over many unfinished animations.
9.  Keep the game culturally inspired, not culturally cluttered.
10. No overengineering and no long-running tests. Use short, bounded
    checks with explicit timeouts.

------------------------------------------------------------------------

## 17. Final experience target

A player should be able to start the game, understand who they are,
learn how to move, enter a beautiful Japanese-inspired research Bureau,
see staff working naturally, meet the department heads, launch a real
model inspection, collect evidence and receive a final inspection
dossier.

The intended feeling is:

**"I have entered a living research institution. I am its Chief
Inspector. The people here are working, the cases matter, and every
conclusion must be supported by evidence."**
