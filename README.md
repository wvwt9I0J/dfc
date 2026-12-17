# DFC: Dark Fight Championship — Iron Corner (v6.1)

> **You don't throw the punches — you are the COACH!** Manage your fighter's height, muscle-to-fat composition, 6-discipline martial arts skill web, camp budget, and live corner tactics to guide an autonomous AI fighter to championship gold inside a 3D MMA Octagon.

![DFC 3D Octagon Cinematic Preview](docs/media/dfc_intro_clash.gif)

**[Watch / Download Full 720p EEVEE 3D Octagon Cinematic (`dfc_intro_clash.mp4`)](client/public/media/dfc_intro_clash.mp4)**

---

## Story & Deep Coaching Gameplay

**DFC (Dark Fight Championship)** is not a button-mashing arcade brawler — it is an **autonomous MMA fighter & tactical corner-coaching simulation.** Inside the cage, your fighter makes striking, clinch, takedown, and submission decisions driven by their unlocked skill web, conditioning, biomechanics, and the real-time instructions you bark from the corner.

### Core Gameplay Systems
- **Autonomous AI Coaching Loop:** Your fighter controls cage movement and exchanges on their own AI brain. You prepare them in camp and call live **Corner Tactics** (`Balanced Center`, `Knockout Blitz!`, `Chop the Legs!`, `Cage & Mat Wrestle!`, `Shell & Counter!`) alongside **Effort Intensity** (`Conserve`, `Normal`, `Extra Effort!`) between punches.
- **Height, Proportional Weight & Muscle-Cardio Biomechanics:** Choosing your fighter's height (`cm`) proportionally sets natural weight and reach. Heavy weight training boosts knockout power and grappling strength, but excessive muscle mass (`43%+`) or high body fat lowers **Mobility**, slows strike speed, and taxes cardio. Cardio training leans the physique, sharpens footwork, and expands oxygen capacity, while severe diet/weight cuts drop down weight classes at the cost of chin durability (`-17%`).
- **6 Martial Arts Disciplines & Branching Skill Web:** Spend Skill Points earned from fights and training camps across **Boxing, Kickboxing, Muay Thai, Freestyle Wrestling, Combat Sambo, and BJJ**. Every unlocked skill directly expands your fighter's live AI repertoire and 3D animation pool.
- **3 League Tiers, Warm-Up Fights & League/Belt Relegation:**
  1. **Lower League (Underground Street Cage):** ~48 street-dressed spectators in hoodies and beanies, industrial barrels, and a street-level judges desk.
  2. **Mid League (National Pro Arena):** 3-tier stadium bleachers, ~115 jersey-wearing fight fans, and an official commission judges desk.
  3. **Top League & Online PvP (World Championship VIP Gala):** 4-tier grand stadium, crimson VIP carpet, gold stanchions, ~215 formal tuxedo/suit/evening-gown spectators, camera flashes, and an obsidian-gold championship judges panel.
  - Jumping straight into top champions without building skills in **side/warm-up fights** risks defeat, **belt loss, and league relegation**.
- **Deep Camp Economy & Physiology:**
  - **Grappling Exertion Multiplier (up to `2.65x`):** Unrested, over-muscled, or high-body-fat fighters gas out rapidly during wrestling scrambles and cage clinches.
  - **Opponent-Scaled Extra Effort:** Pushing `Extra Effort!` gives a surge against weaker/even opponents, never grants an instant free win over elite champions, automatically cuts off below `22%` stamina, and carries a **`+38%` counter-strike exposure** penalty.
  - **`$1,200` Camp Budget, Diminishing Returns & Ring Rust:** Spamming the same drill back-to-back yields diminishing gains (`100% -> 70% -> 45% -> 20%`). Over-resting before fight night triggers a Round 1 **Ring Rust** penalty.
  - **Live Cage Wounds & Sports Clinic:** Cuts, bruised ribs, and thigh trauma render live on the 3D shader during bouts and persist as post-match recovery timers — heal naturally with rest or speed recovery (`-6` days) at the **Sports Physician & Cryotherapy Clinic (`$450`)**.

---

## Multi-Language Technology Stack & Architecture

```mermaid
flowchart LR
    WEB["React 19 + TypeScript + Three.js Cel-3D (Vite 6)"] -->|REST + Anti-Cheat| GO["Go 1.25 Server & Kinetic Choreographer API"]
    GO -->|PostgreSQL 17 + RLS| SB["Supabase Cloud Database & Auth"]
    WEB <-->|80 Clips @ 30fps + Morphs| GLB["Blender 5.3 EEVEE + GLB/FBX Pipeline"]
    CPP["C++20 Biomechanics Physics DLL"] --> UNITY["Unity 6 URP 17 + C#"]
    GLB --> UNITY
    PS["Photoshop PSD 4-Zone Tattoos & Python Pillow/FFmpeg"] --> GLB
    CS["C# .NET 9 Desktop Launcher"] --> WEB
    CS --> GO
```

| Layer | Technologies & Tools | Role |
| --- | --- | --- |
| **Web Client & 3D Stage** | React 19, TypeScript, Vite 6, Three.js, Framer Motion, Web Audio API | 360° Interactive 8-sided MMA Octagon, Spider-Verse/Comic Cel-Outline GPU shaders, live bruise/cut shaders, `InstancedMesh` league bleachers & autonomous corner HUD |
| **Authoritative Backend & Anti-Cheat** | Go 1.25, `golang.org/x/time/rate` | Fighter build validation, XSS/stat-tampering rejection (`HTTP 422`), adaptive AI kinetic choreographer (`/api/choreograph-exchange`), strict security headers |
| **Biomechanics Physics Core** | C++20 (`engine-cpp/`) | Mobility stiffness, muscle-oxygen tax, grappling exertion multiplier, knockback, takedown probability & native `dfc_physics.dll` |
| **3D Character & Animation Pipeline** | Blender 5.3 (`blender-pipeline/v4/`), Python, EEVEE, FFmpeg | 7.9-head graphic-novel anatomy, `BVHTree`/`KDTree` zero-clipping sleeved outfits & tight MMA shorts, **80 baked clips @ 30 FPS** (19 paired grappling sequences), 9 portraits + 720p EEVEE cinematic |
| **Unity 6 & Desktop** | Unity 6 (`6000.7.0f1`) URP 17, HLSL Shader, C# .NET 9 | 80-clip Animator Builder, Cel-Halftone URP Shader, native C++ DLL bridge & `.NET 9` desktop launcher |
| **Textures & Art Pipeline** | Adobe Photoshop `.psd` Scripts, Python Pillow | 4-zone anatomical tattoo atlas (chest/back/left-arm/right-arm), comic ink face/body/wrap/hoodie maps & 6 visual tutorial cards |
| **Database & Verification** | Supabase PostgreSQL 17 (RLS), Vitest, TestSprite MCP | Leaderboard, career/fighter cloud sync, 12/12 unit & physics tests & live end-to-end verification |

---

## 3D Character Design, Sleeved Outfits & Cinematic Showcase

### 1. Graphic-Novel Anatomy, Face Archetypes & Hairstyles
![DFC 3D Anatomy and Hairstyles](docs/media/sheet_06_v6_human_anatomy_shorts_hairs.png)

### 2. Zero-Clipping Sleeved Upper Outfits & Athletic MMA Shorts
![DFC Sleeved Outfits and MMA Shorts](docs/media/sheet_08_v7_outfits_shorts.png)

### 3. Blender EEVEE Dark-Octagon Cinematic Stills
![DFC Cinematic Frames](docs/media/sheet_07_v6_cinematic_frames.png)

---

## How to Play (6-Step Visual Guide)

### Step 1 — Sculpt Physical Identity, Face, Hair, Tattoos & Cage Gear
![Step 1: Fighter Creation and Cosmetics](client/public/guide/step_1.png)
Set height, proportional weight and reach, pick from 4 human face shapes, 11 hairstyles, 4-zone body tattoos, wraps/bandages, and sleeved upper outfits.

### Step 2 — Unlock Techniques Across 6 Martial Arts Trees
![Step 2: Martial Arts Skill Web](client/public/guide/step_2.png)
Spend Skill Points gained from training and bouts to unlock new punches, kicks, clinch knees, takedowns, and submissions.

### Step 3 — Balance Budget, Muscle/Cardio Physics & Diminishing Returns
![Step 3: Coach Camp and Diminishing Returns](client/public/guide/step_3.png)
Manage your `$1,200` camp budget carefully — repeating the same drill lowers efficiency (`100% -> 70% -> 45% -> 20%`), while over-resting risks Round 1 Ring Rust.

### Step 4 — Climb 3 League Tiers, Take Warm-Up Fights & Defend Belts
![Step 4: League Progression and Champions](client/public/guide/step_4.png)
Rise from Underground Street cages to National Pro arenas and the World Championship VIP Gala. Build up in warm-up bouts before challenging main contenders or risk relegation.

### Step 5 — Call Live Octagon Tactics & Manage Effort Intensity
![Step 5: Live Octagon Tactics and Effort Control](client/public/guide/step_5.png)
Adapt your corner gameplan mid-round, watch your fighter's grappling exertion load, and toggle `EXTRA EFFORT!` selectively at high stamina.

### Step 6 — Heal Post-Match Wounds, Visit the Clinic & Compete Online
![Step 6: Recovery Clinic and Online PvP Arena](client/public/guide/step_6.png)
Recover from cuts and limb trauma through rest or the Sports Physician & Cryotherapy Clinic, then test your build in the Go Anti-Cheat & Supabase Online PvP Arena.

---

## Setup & Running Locally or on Vercel

> **Security Note:** This repository contains **zero live API keys, secrets, or `.env` files.** Local `.env` configs stay ignored via `.gitignore`; configure environment variables from the provided `.example` templates.

### 1. Configure Environment Variables
```bash
# Frontend Client (React / Vite)
cp client/.env.example client/.env

# Backend Server (Go 1.25)
cp server-go/.env.example server-go/.env

# Optional MCP Config Template
cp .mcp.example.json .mcp.json
```

Fill in your own **Supabase Project URL** and **Publishable Key** inside `client/.env` and `server-go/.env` (never expose secret keys in client-side code).

### 2. Start Backend & Frontend Locally
```bash
# 1) Go Anti-Cheat & Choreography API (:8787)
cd server-go
go run .

# 2) React + Three.js 3D Client (:5173)
cd client
npm install
npm run dev
```

### 3. Run Tests & Production Builds
```bash
# Frontend Unit Tests & Production Build
cd client
npm test -- --run
npm run build

# Go Server Unit & Security Tests
cd ../server-go
go test -count=1 -v ./...

# Live Integration & Asset Suite (requires :8787 & :5173 running)
node testsprite_tests/run_testsprite_checks.mjs --live
```

### 4. Deploy Frontend to Vercel
A ready-to-use [`vercel.json`](vercel.json) is included at the repository root:
1. Import the GitHub repository into Vercel (Root Directory: `.`).
2. Add these keys under **Project Settings -> Environment Variables**:
   - `VITE_SUPABASE_URL` — Your Supabase project URL
   - `VITE_SUPABASE_PUBLISHABLE_KEY` — Your public Supabase publishable / anon key
   - `VITE_GO_SERVER_URL` — HTTPS URL of your hosted `server-go` backend
3. Deploy — Vercel will automatically install dependencies and serve `client/dist`.
