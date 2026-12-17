// ============================================================================
// DFC 8-SIDED 3D MMA OCTAGON CAGE, LEAGUE-SCALED CROWD & RINGSIDE JUDGES
// - Alt Lig (Tier 1): ~48 sokak tarzı seyirci (kapüşonlu, bere, sokak jürisi)
// - Orta Lig (Tier 2): 3 kademeli tribün, ~115 spor formalı seyirci & komisyon jürisi
// - Üst Lig / Online (Tier 3): 4 kademeli arena + VIP kadife bar, ~215 smokin/takım
//   elbise/gece elbiseli zengin seyirci, altın şampiyonluk jürisi & kamera flaşları
// ============================================================================
import * as THREE from 'three';

export type ArenaThemeId = 'underground_gym' | 'pro_spotlight_cage' | 'brutalist_monolith';
export type LeagueArenaTier = 1 | 2 | 3;

export interface OctagonArenaHandle {
  group: THREE.Group;
  tier: LeagueArenaTier;
  update(elapsedSec: number, excitement: number): void;
  dispose(): void;
}

interface CrowdMemberMeta {
  baseX: number;
  baseY: number;
  baseZ: number;
  yaw: number;
  scaleY: number;
  phase: number;
  cheerBias: number;
}

function createRng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function buildMmaOctagonCage(
  scene: THREE.Scene,
  theme: ArenaThemeId,
  explicitTier?: LeagueArenaTier
): OctagonArenaHandle {
  const tier: LeagueArenaTier =
    explicitTier ?? (theme === 'underground_gym' ? 1 : theme === 'pro_spotlight_cage' ? 2 : 3);

  const group = new THREE.Group();
  scene.add(group);

  const geoms: THREE.BufferGeometry[] = [];
  const mats: THREE.Material[] = [];
  const texs: THREE.Texture[] = [];

  const trackGeo = <T extends THREE.BufferGeometry>(g: T): T => {
    geoms.push(g);
    return g;
  };
  const trackMat = <T extends THREE.Material>(m: T): T => {
    mats.push(m);
    return m;
  };

  const loader = new THREE.TextureLoader();
  const canvasFile =
    theme === 'underground_gym'
      ? './textures/octagon_canvas_1.png'
      : theme === 'pro_spotlight_cage'
        ? './textures/octagon_canvas_2.png'
        : './textures/octagon_canvas_3.png';

  const canvasTex = loader.load(canvasFile);
  canvasTex.colorSpace = THREE.SRGBColorSpace;
  canvasTex.anisotropy = 4;
  texs.push(canvasTex);

  const chainTex = loader.load('./textures/cage_chainlink.png');
  chainTex.wrapS = THREE.RepeatWrapping;
  chainTex.wrapT = THREE.RepeatWrapping;
  chainTex.repeat.set(9, 6);
  texs.push(chainTex);

  const cageRadius = 3.75;
  const fenceHeight = 1.85;
  const platformHeight = 0.36;

  // 1. 8 KÖŞELİ OKTAGON PLATFORMU & SALON TABANI
  const apronMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: tier === 3 ? 0x11121a : 0x0b0b0f,
      roughness: 0.65,
      metalness: tier === 3 ? 0.42 : 0.25,
    })
  );
  const canvasMat = trackMat(
    new THREE.MeshStandardMaterial({
      map: canvasTex,
      roughness: 0.78,
      metalness: 0.04,
    })
  );

  const platform = new THREE.Mesh(
    trackGeo(new THREE.CylinderGeometry(cageRadius + 0.24, cageRadius + 0.32, platformHeight, 8)),
    [apronMat, canvasMat, apronMat]
  );
  platform.rotation.y = Math.PI / 8;
  platform.position.y = -platformHeight / 2;
  platform.receiveShadow = true;
  group.add(platform);

  const hallFloor = new THREE.Mesh(
    trackGeo(new THREE.CircleGeometry(22, 40)),
    trackMat(
      new THREE.MeshStandardMaterial({
        color: tier === 1 ? 0x07080b : tier === 2 ? 0x05060b : 0x09050a,
        roughness: 0.9,
      })
    )
  );
  hallFloor.rotation.x = -Math.PI / 2;
  hallFloor.position.y = -platformHeight;
  group.add(hallFloor);

  // 2. 8 KÖŞE DİREKLER + TEL ÖRGÜ DUVARLARI + KAFES RAYLARI
  const vertices: THREE.Vector3[] = [];
  for (let i = 0; i < 8; i++) {
    const angle = Math.PI / 8 + i * (Math.PI / 4);
    vertices.push(new THREE.Vector3(Math.cos(angle) * cageRadius, 0, Math.sin(angle) * cageRadius));
  }

  const blackPadMat = trackMat(new THREE.MeshPhysicalMaterial({ color: 0x121318, roughness: 0.38, clearcoat: 0.3 }));
  const redPadMat = trackMat(new THREE.MeshPhysicalMaterial({ color: 0xb91c1c, roughness: 0.36, clearcoat: 0.35 }));
  const bluePadMat = trackMat(new THREE.MeshPhysicalMaterial({ color: 0x1d4ed8, roughness: 0.36, clearcoat: 0.35 }));
  const railMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: tier === 3 ? 0xd4af37 : theme === 'brutalist_monolith' ? 0xe4e4e7 : 0x18181f,
      roughness: 0.34,
      metalness: tier === 3 ? 0.72 : 0.55,
    })
  );
  const fenceMat = trackMat(
    new THREE.MeshStandardMaterial({
      map: chainTex,
      transparent: true,
      alphaTest: 0.22,
      opacity: 0.88,
      side: THREE.DoubleSide,
      metalness: 0.65,
      roughness: 0.32,
    })
  );

  for (let i = 0; i < 8; i++) {
    const v1 = vertices[i];
    const v2 = vertices[(i + 1) % 8];

    const pillarMat = i === 3 || i === 4 ? redPadMat : i === 0 || i === 7 ? bluePadMat : blackPadMat;
    const pillar = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.115, 0.115, fenceHeight + 0.12, 16)), pillarMat);
    pillar.position.set(v1.x, fenceHeight / 2, v1.z);
    pillar.castShadow = true;
    group.add(pillar);

    const mid = new THREE.Vector3().addVectors(v1, v2).multiplyScalar(0.5);
    const segLen = v1.distanceTo(v2);
    const angle = Math.atan2(v2.z - v1.z, v2.x - v1.x);

    const panel = new THREE.Mesh(trackGeo(new THREE.PlaneGeometry(segLen - 0.16, fenceHeight - 0.14)), fenceMat);
    panel.position.set(mid.x, fenceHeight / 2, mid.z);
    panel.rotation.y = -angle;
    group.add(panel);

    for (const yPos of [0.07, fenceHeight]) {
      const beam = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.055, 0.055, segLen, 12)), railMat);
      beam.position.set(mid.x, yPos, mid.z);
      beam.rotation.z = Math.PI / 2;
      beam.rotation.y = -angle;
      group.add(beam);
    }
  }

  // 3. TEPE ARENA IŞIK KAFESİ (TRUSS) — LİGE GÖRE ZENGİNLEŞİR
  const trussGroup = new THREE.Group();
  trussGroup.position.y = 4.45;
  const trussRing = new THREE.Mesh(
    trackGeo(new THREE.TorusGeometry(tier === 3 ? 3.25 : 2.85, tier === 3 ? 0.08 : 0.065, 8, tier === 3 ? 16 : 8)),
    trackMat(
      new THREE.MeshStandardMaterial({
        color: tier === 3 ? 0xca8a04 : 0x27272f,
        metalness: 0.85,
        roughness: 0.24,
      })
    )
  );
  trussRing.rotation.x = Math.PI / 2;
  trussGroup.add(trussRing);

  const lampColor = tier === 1 ? 0xffcb78 : tier === 2 ? 0xe0f2fe : 0xfef08a;
  const lampGlowMat = trackMat(new THREE.MeshBasicMaterial({ color: lampColor }));
  const lampCount = tier === 3 ? 12 : 8;
  for (let i = 0; i < lampCount; i++) {
    const ang = (i / lampCount) * Math.PI * 2;
    const rad = tier === 3 ? 3.2 : 2.8;
    const lamp = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.32, 0.09, 0.18)), lampGlowMat);
    lamp.position.set(Math.cos(ang) * rad, -0.08, Math.sin(ang) * rad);
    lamp.lookAt(0, 1.0, 0);
    trussGroup.add(lamp);
  }
  group.add(trussGroup);

  // 4. LİGE GÖRE MİMARİ ÇEVRE, TRİBÜNLER & JÜRİ MASASI
  buildTierEnvironmentProps(group, tier, cageRadius, platformHeight, trackGeo, trackMat);
  buildJudgesDeskAndPanel(group, tier, platformHeight, trackGeo, trackMat);

  // 5. INSTANCED LİG SEYİRCİLERİ (~6 Draw Call -> Ultra Akıcı 60FPS!)
  const crowdSystem = buildLeagueCrowdInstanced(group, tier, platformHeight, trackGeo, trackMat);

  return {
    group,
    tier,
    update(elapsedSec: number, excitement: number) {
      crowdSystem.update(elapsedSec, excitement);
    },
    dispose() {
      scene.remove(group);
      geoms.forEach((g) => g.dispose());
      mats.forEach((m) => m.dispose());
      texs.forEach((t) => t.dispose());
    },
  };
}

function buildTierEnvironmentProps(
  group: THREE.Group,
  tier: LeagueArenaTier,
  cageRadius: number,
  platformHeight: number,
  trackGeo: <T extends THREE.BufferGeometry>(g: T) => T,
  trackMat: <T extends THREE.Material>(m: T) => T
): void {
  const floorY = -platformHeight;

  if (tier === 1) {
    // Alt Lig: Yeraltı Sokak Kafesi — variller, beton sütunlar & sarı sokak bariyeri
    const barrelMat = trackMat(new THREE.MeshStandardMaterial({ color: 0x3f3f46, roughness: 0.6, metalness: 0.45 }));
    const rustMat = trackMat(new THREE.MeshStandardMaterial({ color: 0x7c2d12, roughness: 0.72, metalness: 0.3 }));
    const concreteMat = trackMat(new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.92 }));

    for (let i = 0; i < 6; i++) {
      const ang = (i / 6) * Math.PI * 2 + 0.35;
      if (Math.sin(ang) > 0.62) continue; // Ön kamerayı kapatma
      const r = 6.95;
      const barrel = new THREE.Mesh(
        trackGeo(new THREE.CylinderGeometry(0.28, 0.28, 0.86, 12)),
        i % 2 === 0 ? barrelMat : rustMat
      );
      barrel.position.set(Math.cos(ang) * r, floorY + 0.43, Math.sin(ang) * r);
      group.add(barrel);
    }
    for (let i = 0; i < 6; i++) {
      const ang = (i / 6) * Math.PI * 2;
      if (Math.sin(ang) > 0.65) continue;
      const col = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.55, 5.2, 0.55)), concreteMat);
      col.position.set(Math.cos(ang) * 9.5, floorY + 2.6, Math.sin(ang) * 9.5);
      group.add(col);
    }
    return;
  }

  // Tier 2 & Tier 3: Çevresel Tribün Basamakları (Ön Kamera Açısı Hariç ~275° Yay!)
  const bleacherMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: tier === 3 ? 0x16121e : 0x111520,
      roughness: 0.78,
      metalness: 0.2,
    })
  );
  const trimMat = trackMat(
    new THREE.MeshBasicMaterial({
      color: tier === 3 ? 0xd97706 : 0x06b6d4,
    })
  );

  const rowSpecs =
    tier === 2
      ? [
          { rIn: 5.15, rOut: 6.25, h: 0.46 },
          { rIn: 6.25, rOut: 7.45, h: 0.92 },
          { rIn: 7.45, rOut: 8.70, h: 1.42 },
        ]
      : [
          { rIn: 5.05, rOut: 6.20, h: 0.44 },
          { rIn: 6.20, rOut: 7.50, h: 0.94 },
          { rIn: 7.50, rOut: 8.95, h: 1.50 },
          { rIn: 8.95, rOut: 10.60, h: 2.15 },
        ];

  // Ring arc omitting front camera sector (theta in [0.34*PI .. 0.66*PI] around +Z)
  const thetaStart = Math.PI * 0.68;
  const thetaLength = Math.PI * 1.64;

  rowSpecs.forEach((row, idx) => {
    const midR = (row.rIn + row.rOut) * 0.5;
    const widthR = row.rOut - row.rIn;
    const stepGeo = trackGeo(new THREE.RingGeometry(row.rIn, row.rOut, 36, 1, thetaStart, thetaLength));
    const stepTop = new THREE.Mesh(stepGeo, bleacherMat);
    stepTop.rotation.x = -Math.PI / 2;
    stepTop.position.y = floorY + row.h;
    group.add(stepTop);

    const wallGeo = trackGeo(new THREE.CylinderGeometry(row.rIn, row.rIn, row.h, 36, 1, true, Math.PI * 0.18, thetaLength));
    const wall = new THREE.Mesh(wallGeo, bleacherMat);
    wall.position.y = floorY + row.h * 0.5;
    group.add(wall);

    if (idx === 0 || (tier === 3 && idx === 3)) {
      const neonRing = new THREE.Mesh(
        trackGeo(new THREE.TorusGeometry(midR - widthR * 0.46, 0.028, 6, 48, thetaLength)),
        trimMat
      );
      neonRing.rotation.x = -Math.PI / 2;
      neonRing.rotation.z = Math.PI * 0.32;
      neonRing.position.y = floorY + row.h + 0.02;
      group.add(neonRing);
    }
  });

  if (tier === 3) {
    // VIP Kırmızı Halı & Altın Kadife Kordon Direkleri
    const carpetMat = trackMat(new THREE.MeshStandardMaterial({ color: 0x6b0f1a, roughness: 0.9 }));
    const vipRing = new THREE.Mesh(
      trackGeo(new THREE.RingGeometry(cageRadius + 0.32, 5.05, 32)),
      carpetMat
    );
    vipRing.rotation.x = -Math.PI / 2;
    vipRing.position.y = floorY + 0.006;
    group.add(vipRing);

    const goldPostMat = trackMat(new THREE.MeshStandardMaterial({ color: 0xeab308, metalness: 0.85, roughness: 0.2 }));
    const velvetRopeMat = trackMat(new THREE.MeshStandardMaterial({ color: 0xb91c1c, roughness: 0.6 }));
    for (let i = 0; i < 12; i++) {
      const ang = (i / 12) * Math.PI * 2;
      if (Math.sin(ang) > 0.72) continue;
      const post = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.032, 0.045, 0.78, 10)), goldPostMat);
      post.position.set(Math.cos(ang) * 4.55, floorY + 0.39, Math.sin(ang) * 4.55);
      group.add(post);

      const orb = new THREE.Mesh(trackGeo(new THREE.SphereGeometry(0.048, 8, 8)), velvetRopeMat);
      orb.position.set(Math.cos(ang) * 4.55, floorY + 0.80, Math.sin(ang) * 4.55);
      group.add(orb);
    }
  }
}

function buildJudgesDeskAndPanel(
  group: THREE.Group,
  tier: LeagueArenaTier,
  platformHeight: number,
  trackGeo: <T extends THREE.BufferGeometry>(g: T) => T,
  trackMat: <T extends THREE.Material>(m: T) => T
): void {
  const floorY = -platformHeight;
  const deskGroup = new THREE.Group();
  // Sol arka çapraz kafes kenarı — kameraları hiç kapatmaz ama tüm açılarda seçilir!
  deskGroup.position.set(-4.35, floorY, -1.95);
  deskGroup.lookAt(0, floorY, 0);

  const deskColor = tier === 1 ? 0x27272a : tier === 2 ? 0x0f172a : 0x09090b;
  const trimColor = tier === 1 ? 0xf59e0b : tier === 2 ? 0x06b6d4 : 0xeab308;

  const deskMat = trackMat(new THREE.MeshStandardMaterial({ color: deskColor, roughness: 0.55, metalness: tier === 3 ? 0.5 : 0.2 }));
  const accentMat = trackMat(new THREE.MeshBasicMaterial({ color: trimColor }));
  const screenMat = trackMat(new THREE.MeshBasicMaterial({ color: tier === 3 ? 0x38bdf8 : 0x22d3ee }));
  const skinMat = trackMat(new THREE.MeshToonMaterial({ color: 0xd29c79 }));

  const suitMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: tier === 1 ? 0x3f3f46 : tier === 2 ? 0x1e3a8a : 0x09090b,
      roughness: 0.65,
    })
  );
  const shirtMat = trackMat(new THREE.MeshBasicMaterial({ color: tier === 1 ? 0x52525b : 0xf8fafc }));
  const hairMat = trackMat(new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.8 }));

  // Jüri Masası (2.6m geniş)
  const tableTop = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(2.65, 0.78, 0.62)), deskMat);
  tableTop.position.set(0, 0.39, 0.25);
  deskGroup.add(tableTop);

  // Masa ön ışıklı DFC şeridi
  const frontStrip = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(2.45, 0.10, 0.04)), accentMat);
  frontStrip.position.set(0, 0.62, 0.57);
  deskGroup.add(frontStrip);

  // 3 Jüri + Puan Monitörleri / Pano
  [-0.82, 0.0, 0.82].forEach((jx) => {
    const torso = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.16, 0.19, 0.52, 10)), suitMat);
    torso.position.set(jx, 0.94, -0.18);
    deskGroup.add(torso);

    // Üst ligde smokin beyaz gömlek & kravat; alt ligde sokak yeleği/kapüşonu
    const collar = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.10, 0.24, 0.12)), shirtMat);
    collar.position.set(jx, 0.98, -0.06);
    deskGroup.add(collar);

    const head = new THREE.Mesh(trackGeo(new THREE.SphereGeometry(0.115, 10, 10)), skinMat);
    head.position.set(jx, 1.32, -0.17);
    deskGroup.add(head);

    if (tier === 1) {
      // Sokak jürisi: bere/şapka
      const cap = new THREE.Mesh(trackGeo(new THREE.SphereGeometry(0.122, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.55)), accentMat);
      cap.position.set(jx, 1.35, -0.17);
      deskGroup.add(cap);
    } else {
      const hair = new THREE.Mesh(trackGeo(new THREE.SphereGeometry(0.12, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.52)), hairMat);
      hair.position.set(jx, 1.34, -0.18);
      deskGroup.add(hair);
    }

    // Masa üstü puan monitörü (Tier 1'de pano/lamba, Tier 2/3'te ışıklı laptop)
    const monitor = new THREE.Mesh(
      trackGeo(new THREE.BoxGeometry(tier === 1 ? 0.28 : 0.34, tier === 1 ? 0.04 : 0.22, 0.16)),
      tier === 1 ? accentMat : screenMat
    );
    monitor.position.set(jx, tier === 1 ? 0.80 : 0.89, 0.16);
    if (tier > 1) monitor.rotation.x = -0.35;
    deskGroup.add(monitor);
  });

  group.add(deskGroup);
}

function buildLeagueCrowdInstanced(
  group: THREE.Group,
  tier: LeagueArenaTier,
  platformHeight: number,
  trackGeo: <T extends THREE.BufferGeometry>(g: T) => T,
  trackMat: <T extends THREE.Material>(m: T) => T
): { update(elapsedSec: number, excitement: number): void } {
  const floorY = -platformHeight;
  const rng = createRng(tier * 4099 + 137);
  const crowd: CrowdMemberMeta[] = [];

  if (tier === 1) {
    // Alt Lig: ~48 samimi sokak seyircisi, kafes dibinde ayakta 2 sıra
    const rings = [
      { count: 22, rMin: 4.55, rMax: 5.05, y: floorY },
      { count: 26, rMin: 5.45, rMax: 6.20, y: floorY + 0.04 },
    ];
    for (const rSpec of rings) {
      for (let i = 0; i < rSpec.count; i++) {
        const ang = (i / rSpec.count) * Math.PI * 2 + (rng() - 0.5) * 0.14;
        // Ön +Z kamera koridorunu (theta 0.32*PI .. 0.68*PI) ve sol jüri masasını boş bırak
        if (Math.sin(ang) > 0.55) continue;
        if (Math.cos(ang) < -0.68 && Math.sin(ang) < -0.15 && Math.sin(ang) > -0.62) continue;
        const rad = rSpec.rMin + rng() * (rSpec.rMax - rSpec.rMin);
        crowd.push({
          baseX: Math.cos(ang) * rad,
          baseY: rSpec.y,
          baseZ: Math.sin(ang) * rad,
          yaw: Math.atan2(-Math.cos(ang), -Math.sin(ang)),
          scaleY: 0.94 + rng() * 0.14,
          phase: rng() * Math.PI * 2,
          cheerBias: 0.3 + rng() * 0.7,
        });
      }
    }
  } else {
    const rowRings =
      tier === 2
        ? [
            { count: 34, r: 5.55, y: floorY + 0.46 },
            { count: 40, r: 6.75, y: floorY + 0.92 },
            { count: 44, r: 8.00, y: floorY + 1.42 },
          ]
        : [
            { count: 36, r: 4.82, y: floorY }, // VIP ön halka!
            { count: 46, r: 5.60, y: floorY + 0.44 },
            { count: 52, r: 6.80, y: floorY + 0.94 },
            { count: 56, r: 8.18, y: floorY + 1.50 },
            { count: 60, r: 9.68, y: floorY + 2.15 },
          ];

    for (const row of rowRings) {
      for (let i = 0; i < row.count; i++) {
        const ang = (i / row.count) * Math.PI * 2 + (rng() - 0.5) * 0.08;
        if (Math.sin(ang) > 0.56) continue; // Ön kamera penceresini aç
        if (row.y <= floorY + 0.5 && Math.cos(ang) < -0.65 && Math.sin(ang) > -0.62 && Math.sin(ang) < -0.10) continue;
        const rad = row.r + (rng() - 0.5) * 0.35;
        crowd.push({
          baseX: Math.cos(ang) * rad,
          baseY: row.y,
          baseZ: Math.sin(ang) * rad,
          yaw: Math.atan2(-Math.cos(ang), -Math.sin(ang)),
          scaleY: 0.94 + rng() * 0.14,
          phase: rng() * Math.PI * 2,
          cheerBias: 0.25 + rng() * 0.75,
        });
      }
    }
  }

  const count = crowd.length;
  if (count === 0) {
    return { update: () => {} };
  }

  // GPU Instanced Meshes (Toplam 5-6 draw call -> akıcı performans!)
  const legsGeo = trackGeo(new THREE.CylinderGeometry(0.14, 0.12, 0.78, 8));
  const torsoGeo = trackGeo(new THREE.CylinderGeometry(0.19, 0.16, 0.58, 8));
  const lapelGeo = trackGeo(new THREE.BoxGeometry(0.11, 0.34, 0.12));
  const headGeo = trackGeo(new THREE.SphereGeometry(0.125, 10, 8));
  const hatGeo = trackGeo(new THREE.SphereGeometry(0.132, 8, 6, 0, Math.PI * 2, 0, Math.PI * 0.55));
  const armGeo = trackGeo(new THREE.CylinderGeometry(0.052, 0.046, 0.44, 6));

  const legsMat = trackMat(new THREE.MeshStandardMaterial({ color: tier === 3 ? 0x09090b : 0x18181b, roughness: 0.8 }));
  const torsoMat = trackMat(new THREE.MeshToonMaterial({ color: 0xffffff }));
  const lapelMat = trackMat(new THREE.MeshBasicMaterial({ color: 0xffffff }));
  const headMat = trackMat(new THREE.MeshToonMaterial({ color: 0xffffff }));
  const hatMat = trackMat(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.75 }));
  const armMat = trackMat(new THREE.MeshToonMaterial({ color: 0xffffff }));

  const legsInst = new THREE.InstancedMesh(legsGeo, legsMat, count);
  const torsoInst = new THREE.InstancedMesh(torsoGeo, torsoMat, count);
  const lapelInst = new THREE.InstancedMesh(lapelGeo, lapelMat, count);
  const headInst = new THREE.InstancedMesh(headGeo, headMat, count);
  const hatInst = new THREE.InstancedMesh(hatGeo, hatMat, count);
  const armLInst = new THREE.InstancedMesh(armGeo, armMat, count);
  const armRInst = new THREE.InstancedMesh(armGeo, armMat, count);

  const skinPalette = [0xf2c9ae, 0xdca583, 0xc48664, 0x9b6447, 0x6f432e];
  const outfitPalette =
    tier === 1
      ? [0x27272a, 0x3f3f46, 0x7f1d1d, 0x365314, 0x1e293b, 0x78350f, 0x581c87] // Sokak hoodies/bomber
      : tier === 2
        ? [0x1d4ed8, 0xbe123c, 0x0f766e, 0x334155, 0xca8a04, 0x0f172a, 0xdc2626] // Spor formaları
        : [0x09090b, 0x172554, 0x450a0a, 0x1e293b, 0x9f1239, 0x064e3b, 0x78350f]; // VIP Smokin & Gala Elbiseleri
  const hatPalette =
    tier === 1
      ? [0xe11d48, 0xf59e0b, 0x18181b, 0x334155, 0x65a30d]
      : tier === 2
        ? [0x1d4ed8, 0xe11d48, 0x0f172a, 0xe2e8f0]
        : [0x18181b, 0x451a03, 0xd4af37, 0x27272a];

  const col = new THREE.Color();
  const isVipGown: boolean[] = [];

  for (let i = 0; i < count; i++) {
    col.setHex(skinPalette[Math.floor(rng() * skinPalette.length)]);
    headInst.setColorAt(i, col);

    const outfitHex = outfitPalette[Math.floor(rng() * outfitPalette.length)];
    col.setHex(outfitHex);
    torsoInst.setColorAt(i, col);
    armLInst.setColorAt(i, col);
    armRInst.setColorAt(i, col);

    const isGown = tier === 3 && (outfitHex === 0x9f1239 || outfitHex === 0x064e3b || outfitHex === 0x78350f);
    isVipGown.push(isGown);

    if (tier === 3) {
      // Beyaz smokin gömleği veya altın gerdanlık/kravat vurgusu
      col.setHex(isGown ? 0xfacc15 : i % 3 === 0 ? 0xf8fafc : 0xfbbf24);
    } else if (tier === 2) {
      col.setHex(i % 2 === 0 ? 0x38bdf8 : 0xf8fafc);
    } else {
      col.setHex(0x18181b);
    }
    lapelInst.setColorAt(i, col);

    col.setHex(hatPalette[Math.floor(rng() * hatPalette.length)]);
    hatInst.setColorAt(i, col);
  }

  for (const inst of [torsoInst, lapelInst, headInst, hatInst, armLInst, armRInst]) {
    if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
    inst.frustumCulled = false;
  }
  legsInst.frustumCulled = false;

  group.add(legsInst, torsoInst, lapelInst, headInst, hatInst, armLInst, armRInst);

  // Tier 3 VIP Kamera Flaşları (Basın fotoğrafçıları + tribün pırıltıları)
  const flashMeshes: Array<{ mesh: THREE.Mesh; phase: number }> = [];
  if (tier === 3) {
    const flashGeo = trackGeo(new THREE.OctahedronGeometry(0.14, 0));
    const flashMat = trackMat(new THREE.MeshBasicMaterial({ color: 0xffffff }));
    for (let f = 0; f < 6; f++) {
      const ang = Math.PI * 0.8 + (f / 6) * Math.PI * 1.35;
      const rad = 5.4 + (f % 3) * 1.6;
      const mesh = new THREE.Mesh(flashGeo, flashMat);
      mesh.position.set(Math.cos(ang) * rad, floorY + 1.55 + (f % 2) * 0.8, Math.sin(ang) * rad);
      mesh.visible = false;
      group.add(mesh);
      flashMeshes.push({ mesh, phase: f * 1.37 });
    }
  }

  const dummy = new THREE.Object3D();

  const applyPose = (elapsedSec: number, excitement: number) => {
    const boost = Math.min(1.0, Math.max(0.0, excitement));
    for (let i = 0; i < count; i++) {
      const m = crowd[i];
      const wave = Math.sin(elapsedSec * (2.6 + boost * 3.8) + m.phase);
      const bob = Math.max(0, wave) * (0.025 + boost * 0.085) * m.cheerBias;
      const sy = m.scaleY;

      // Legs
      dummy.position.set(m.baseX, m.baseY + 0.39 * sy, m.baseZ);
      dummy.rotation.set(0, m.yaw, 0);
      dummy.scale.set(isVipGown[i] ? 1.25 : 1.0, sy, isVipGown[i] ? 1.25 : 1.0);
      dummy.updateMatrix();
      legsInst.setMatrixAt(i, dummy.matrix);

      // Torso
      dummy.position.set(m.baseX, m.baseY + 1.04 * sy + bob, m.baseZ);
      dummy.rotation.set(wave * 0.05, m.yaw, 0);
      dummy.scale.set(1.0, sy, 1.0);
      dummy.updateMatrix();
      torsoInst.setMatrixAt(i, dummy.matrix);

      // Inner V-shirt / Tie / Hoodie zip front
      const fwdX = Math.sin(m.yaw) * 0.14;
      const fwdZ = Math.cos(m.yaw) * 0.14;
      dummy.position.set(m.baseX + fwdX, m.baseY + 1.07 * sy + bob, m.baseZ + fwdZ);
      dummy.rotation.set(wave * 0.05, m.yaw, 0);
      dummy.scale.set(tier === 1 ? 0.65 : 1.0, sy, 1.0);
      dummy.updateMatrix();
      lapelInst.setMatrixAt(i, dummy.matrix);

      // Head
      dummy.position.set(m.baseX, m.baseY + 1.44 * sy + bob * 1.15, m.baseZ);
      dummy.rotation.set(0, m.yaw, wave * 0.04);
      dummy.scale.setScalar(1.0);
      dummy.updateMatrix();
      headInst.setMatrixAt(i, dummy.matrix);

      // Hat / Beanie / Hair
      dummy.position.set(m.baseX, m.baseY + 1.47 * sy + bob * 1.15, m.baseZ);
      dummy.rotation.set(tier === 1 ? -0.15 : 0, m.yaw, 0);
      dummy.scale.setScalar(tier === 1 || (i % 3 !== 0) ? 1.0 : 0.92);
      dummy.updateMatrix();
      hatInst.setMatrixAt(i, dummy.matrix);

      // Left & Right Cheering Arms
      const rightX = Math.cos(m.yaw);
      const rightZ = -Math.sin(m.yaw);
      const cheerUp = (tier === 3 ? 0.15 : 0.45) + boost * 0.85 * m.cheerBias;
      const armPitch = Math.max(0.05, Math.sin(elapsedSec * (3.2 + boost * 4.5) + m.phase) * 0.45 + cheerUp);

      for (const s of [-1, 1]) {
        const inst = s === -1 ? armLInst : armRInst;
        dummy.position.set(
          m.baseX + rightX * s * 0.23,
          m.baseY + 1.12 * sy + bob + armPitch * 0.18,
          m.baseZ + rightZ * s * 0.23
        );
        dummy.rotation.set(-armPitch * 1.35, m.yaw, s * (0.28 + armPitch * 0.45));
        dummy.scale.setScalar(sy);
        dummy.updateMatrix();
        inst.setMatrixAt(i, dummy.matrix);
      }
    }

    for (const inst of [legsInst, torsoInst, lapelInst, headInst, hatInst, armLInst, armRInst]) {
      inst.instanceMatrix.needsUpdate = true;
    }

    if (flashMeshes.length > 0) {
      for (const fl of flashMeshes) {
        const pulse = Math.sin(elapsedSec * (8.5 + boost * 6.0) + fl.phase * 7.0);
        const on = pulse > (boost > 0.25 ? 0.84 : 0.96);
        fl.mesh.visible = on;
        if (on) fl.mesh.scale.setScalar(0.8 + boost * 1.3);
      }
    }
  };

  applyPose(0, 0);
  return { update: applyPose };
}
