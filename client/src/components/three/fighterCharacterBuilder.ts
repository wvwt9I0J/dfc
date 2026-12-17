// ============================================================================
// DFC ORGANIC 3D MMA FIGHTER ANATOMY & COSMETICS BUILDER
// Referans Sentezi:
// - @never.seen.red: Sifu / Street Fighter 6 tarzı pürüzsüz 3D PBR cilt, doğal kas kıvrımları,
//   açık yaka/ense kapüşonlu antrenman yeleği, nakışlı Muay Thai & Kickboks şortları
// - @betonyumruklar: Atletik 7.5-8 baş oranlı MMA anatomisi (trapez, deltoid, göğüs lobları,
//   6-pack karın kasları, bükülebilir dirsek/diz eklemleri, açık parmak MMA eldiveni ve sargı)
// ============================================================================
import * as THREE from 'three';
import type { FighterCosmetics, FightPose } from '../../types/game';

export interface StageFighterVisual {
  heightCm: number;
  musclePct: number;
  bodyFatPct: number;
  stance: 'orthodox' | 'southpaw';
  cosmetics: FighterCosmetics;
  pose: FightPose;
  xPos?: number;
  facing: 1 | -1;
}

export interface ArticulatedFighterRig {
  root: THREE.Group;
  hips: THREE.Group;
  spine: THREE.Group;
  neck: THREE.Group;
  head: THREE.Group;
  leftShoulder: THREE.Group;
  leftElbow: THREE.Group;
  rightShoulder: THREE.Group;
  rightElbow: THREE.Group;
  leftHip: THREE.Group;
  leftKnee: THREE.Group;
  rightHip: THREE.Group;
  rightKnee: THREE.Group;
}

function loadContextSafeTexture(url: string, repeatX = 1, repeatY = 1): THREE.Texture {
  const loader = new THREE.TextureLoader();
  const tex = loader.load(url);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildOrganicFighterRig(
  v: StageFighterVisual,
  showVestInShowcase: boolean
): ArticulatedFighterRig {
  const root = new THREE.Group();

  // Zemin temas gölgesi (dövüşçünün oktagon kanvasına sağlam bastığını gösterir)
  const contactShadow = new THREE.Mesh(
    new THREE.CircleGeometry(0.46, 24),
    new THREE.MeshBasicMaterial({
      color: 0x000000,
      transparent: true,
      opacity: 0.42,
      depthWrite: false,
    })
  );
  contactShadow.rotation.x = -Math.PI / 2;
  contactShadow.position.y = 0.008;
  root.add(contactShadow);

  // Antropometrik Ölçekler
  const hScale = v.heightCm / 180;
  const mNorm = Math.max(0, Math.min(1, (v.musclePct - 24) / 34)); // 0..1
  const fNorm = Math.max(0, Math.min(1, (v.bodyFatPct - 6) / 24)); // 0..1

  const muscleScale = 0.88 + mNorm * 0.36;
  const waistScale = 0.86 + fNorm * 0.34 + mNorm * 0.06;

  // PBR Subsurface Benzeri Canlı Cilt Materyali
  const skinBump = loadContextSafeTexture('./textures/skin_bump.png', 3, 3);
  const baseSkinColor = new THREE.Color(v.cosmetics.skinTone);
  const skinMat = new THREE.MeshPhysicalMaterial({
    color: baseSkinColor,
    roughness: 0.46,
    metalness: 0.02,
    clearcoat: 0.14,
    clearcoatRoughness: 0.45,
    sheen: 0.35,
    sheenRoughness: 0.5,
    sheenColor: new THREE.Color('#ffbfa3'),
    bumpMap: skinBump,
    bumpScale: 0.0035,
  });

  const shortsPattern = loadContextSafeTexture('./textures/shorts_muay_pattern.png', 1, 1);
  const shortsMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(v.cosmetics.shortsPrimaryColor),
    roughness: 0.55,
    metalness: 0.08,
    sheen: 0.25,
    bumpMap:
      v.cosmetics.shortsStyle === 'muay_web' || v.cosmetics.shortsStyle === 'noir_gold'
        ? shortsPattern
        : undefined,
    bumpScale: 0.008,
  });

  const accentMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(v.cosmetics.shortsAccentColor),
    roughness: 0.32,
    metalness: 0.35,
  });

  const gloveLeatherMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(v.cosmetics.gloveColor),
    roughness: 0.28,
    metalness: 0.12,
    clearcoat: 0.45,
    clearcoatRoughness: 0.25,
  });

  const tapeMat = new THREE.MeshStandardMaterial({
    color: 0xf4f4f5,
    roughness: 0.78,
  });

  const vestMat = new THREE.MeshStandardMaterial({
    color: 0x16161d,
    roughness: 0.72,
    metalness: 0.06,
  });

  const tattooMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(baseSkinColor).lerp(new THREE.Color('#13232c'), 0.62),
    roughness: 0.48,
  });

  const wearVest = v.cosmetics.walkoutHoodie && showVestInShowcase;

  // ==========================================================================
  // 1. KALÇA & FIGHT SHORTS GÖVDESİ (HIPS)
  // ==========================================================================
  const hips = new THREE.Group();
  hips.position.set(0, 0.98 * hScale, 0);
  root.add(hips);

  // Pelvis / Şort Üst Kesimi (Yuvarlatılmış eliptik silindir — küp değil!)
  const pelvisMesh = new THREE.Mesh(
    new THREE.CylinderGeometry(0.165 * waistScale, 0.175 * muscleScale, 0.19, 24),
    shortsMat
  );
  pelvisMesh.scale.set(1.08, 1, 0.78);
  pelvisMesh.castShadow = true;
  hips.add(pelvisMesh);

  // Elastik Şampiyon / Muay Thai Kemer Bandı + Ön Arma Plakası
  const beltBand = new THREE.Mesh(
    new THREE.CylinderGeometry(0.169 * waistScale, 0.168 * waistScale, 0.062, 24),
    accentMat
  );
  beltBand.scale.set(1.09, 1, 0.8);
  beltBand.position.y = 0.085;
  hips.add(beltBand);

  const beltPatch = new THREE.Mesh(
    new THREE.CapsuleGeometry(0.028, 0.055, 6, 12),
    new THREE.MeshStandardMaterial({ color: 0xfafafa, roughness: 0.3 })
  );
  beltPatch.rotation.z = Math.PI / 2;
  beltPatch.position.set(0, 0.085, 0.136 * waistScale);
  hips.add(beltPatch);

  // ==========================================================================
  // 2. ANATOMİK V-TAPER GÖVDE, GÖĞÜS KASLARI & 6-PACK ABS (SPINE)
  // ==========================================================================
  const spine = new THREE.Group();
  spine.position.set(0, 0.1, 0);
  hips.add(spine);

  // LatheGeometry ile organik atletik gövde profili (bel -> kaburga -> geniş sırt/göğüs)
  const torsoProfile = [
    new THREE.Vector2(0.148 * waistScale, 0.0),
    new THREE.Vector2(0.156 * waistScale, 0.11 * hScale),
    new THREE.Vector2(0.178 * muscleScale, 0.24 * hScale),
    new THREE.Vector2(0.205 * muscleScale, 0.37 * hScale),
    new THREE.Vector2(0.185 * muscleScale, 0.46 * hScale),
    new THREE.Vector2(0.085, 0.5 * hScale),
  ];
  const torsoGeom = new THREE.LatheGeometry(torsoProfile, 28);
  const torsoMesh = new THREE.Mesh(torsoGeom, wearVest ? vestMat : skinMat);
  torsoMesh.scale.set(1.12, 1, 0.72);
  torsoMesh.castShadow = true;
  spine.add(torsoMesh);

  if (!wearVest) {
    // Sağ ve Sol Göğüs Kası Plakaları (Doğal, geniş ve atletik erkek göğüs formu — yuvarlak top görüntüsü yok!)
    for (const side of [-1, 1] as const) {
      const pec = new THREE.Mesh(new THREE.SphereGeometry(0.108 * muscleScale, 20, 16), skinMat);
      pec.scale.set(1.22, 0.64, 0.34);
      pec.position.set(side * 0.088 * muscleScale, 0.355 * hScale, 0.095 * muscleScale);
      pec.rotation.z = side * -0.08;
      pec.castShadow = true;
      spine.add(pec);
    }

    // Üst Göğüs Dövmesi (İnce şerit mürekkep yazısı — göğüs kasını boyamak yerine gerçekçi dövme şeridi)
    if (v.cosmetics.tattooStyle === 'chest_script' || v.cosmetics.tattooStyle === 'tribal_back') {
      const chestInk = new THREE.Mesh(
        new THREE.CapsuleGeometry(0.011, 0.17 * muscleScale, 4, 10),
        tattooMat
      );
      chestInk.rotation.z = Math.PI / 2;
      chestInk.position.set(0, 0.405 * hScale, 0.125 * muscleScale);
      spine.add(chestInk);
    }

    // Sırt Kanat Kasları (Latissimus Dorsi V-Taper)
    for (const side of [-1, 1] as const) {
      const lat = new THREE.Mesh(
        new THREE.CapsuleGeometry(0.072 * muscleScale, 0.18 * hScale, 10, 16),
        v.cosmetics.tattooStyle === 'tribal_back' ? tattooMat : skinMat
      );
      lat.scale.set(0.85, 1, 0.65);
      lat.position.set(side * 0.145 * muscleScale, 0.29 * hScale, -0.055);
      lat.rotation.z = side * -0.22;
      spine.add(lat);
    }

    // 6-Pack Karın Kasları (Yağ oranı düşük olduğunda belirgin organik loblar)
    if (v.bodyFatPct <= 17.5) {
      const abRelief = Math.max(0.25, 1 - (v.bodyFatPct - 6) / 13);
      for (let row = 0; row < 3; row++) {
        for (const side of [-1, 1] as const) {
          const ab = new THREE.Mesh(new THREE.SphereGeometry(0.038 * muscleScale, 14, 12), skinMat);
          ab.scale.set(1.15, 0.78, 0.45 * abRelief);
          ab.position.set(
            side * 0.044 * muscleScale,
            (0.095 + row * 0.068) * hScale,
            0.112 * waistScale
          );
          spine.add(ab);
        }
      }
    }
  } else {
    // @never.seen.red Tarzı Fermuarlı Kolsuz Antrenman Yeleği + Ensede Açık Kapüşon Yakası (Yüzü ASLA kapatmaz!)
    const zipperLine = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.008, 0.42 * hScale, 4, 8),
      accentMat
    );
    zipperLine.position.set(0, 0.24 * hScale, 0.148 * muscleScale);
    spine.add(zipperLine);

    const openHoodCollar = new THREE.Mesh(
      new THREE.TorusGeometry(0.115, 0.036, 12, 24, Math.PI * 1.35),
      vestMat
    );
    openHoodCollar.rotation.set(Math.PI * 0.55, 0, Math.PI * 0.82);
    openHoodCollar.position.set(0, 0.49 * hScale, -0.02);
    spine.add(openHoodCollar);
  }

  // Trapez Kasları (Omuz-Boyun Geçişi)
  for (const side of [-1, 1] as const) {
    const trap = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.055 * muscleScale, 0.12, 8, 14),
      wearVest ? vestMat : skinMat
    );
    trap.rotation.z = side * 1.05;
    trap.position.set(side * 0.095 * muscleScale, 0.47 * hScale, -0.01);
    spine.add(trap);
  }

  // ==========================================================================
  // 3. BOYUN, HEYKELTIRAŞ YÜZ ANATOMİSİ & SAÇ STİLLERİ (NECK & HEAD)
  // ==========================================================================
  const neck = new THREE.Group();
  neck.position.set(0, 0.49 * hScale, 0);
  spine.add(neck);

  const neckCyl = new THREE.Mesh(
    new THREE.CylinderGeometry(0.058 * muscleScale, 0.068 * muscleScale, 0.1, 18),
    skinMat
  );
  neckCyl.position.y = 0.04;
  neck.add(neckCyl);

  const head = new THREE.Group();
  head.position.set(0, 0.085, 0.01);
  neck.add(head);

  // Kafatası Kubbesi
  const cranium = new THREE.Mesh(new THREE.SphereGeometry(0.114, 28, 24), skinMat);
  cranium.scale.set(0.91, 1.05, 0.98);
  cranium.position.set(0, 0.115, 0);
  cranium.castShadow = true;
  head.add(cranium);

  // Keskin Çene & Elmacık Kemiği Hattı (Chiseled Jawline)
  const jaw = new THREE.Mesh(new THREE.CapsuleGeometry(0.076, 0.048, 12, 20), skinMat);
  jaw.scale.set(0.95, 0.92, 0.88);
  jaw.position.set(0, 0.058, 0.018);
  head.add(jaw);

  const chinPoint = new THREE.Mesh(new THREE.SphereGeometry(0.036, 14, 12), skinMat);
  chinPoint.scale.set(1.1, 0.85, 0.95);
  chinPoint.position.set(0, 0.018, 0.068);
  head.add(chinPoint);

  // Burun Köprüsü & Ucu
  const nose = new THREE.Mesh(new THREE.ConeGeometry(0.019, 0.058, 10), skinMat);
  nose.rotation.x = Math.PI * 0.42;
  nose.position.set(0, 0.095, 0.112);
  head.add(nose);

  // Dudak / Sert Dövüşçü Ağız Çizgisi
  const mouth = new THREE.Mesh(
    new THREE.CapsuleGeometry(0.007, 0.036, 4, 8),
    new THREE.MeshStandardMaterial({ color: new THREE.Color(baseSkinColor).multiplyScalar(0.62) })
  );
  mouth.rotation.z = Math.PI / 2;
  mouth.position.set(0, 0.052, 0.098);
  head.add(mouth);

  // Gözler (Sklera + İris) ve Çatık Kaşlar
  const scleraMat = new THREE.MeshBasicMaterial({ color: 0xf8fafc });
  const pupilMat = new THREE.MeshBasicMaterial({ color: 0x09090b });
  const hairColorMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(v.cosmetics.hairColor),
    roughness: 0.72,
  });

  for (const side of [-1, 1] as const) {
    const eyeWhite = new THREE.Mesh(new THREE.SphereGeometry(0.016, 12, 10), scleraMat);
    eyeWhite.scale.set(1.25, 0.72, 0.5);
    eyeWhite.position.set(side * 0.038, 0.115, 0.098);
    head.add(eyeWhite);

    const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.009, 10, 10), pupilMat);
    pupil.position.set(side * 0.038, 0.115, 0.106);
    head.add(pupil);

    // Çatık MMA Kaşı
    const brow = new THREE.Mesh(new THREE.CapsuleGeometry(0.007, 0.028, 4, 8), hairColorMat);
    brow.rotation.z = Math.PI / 2 + side * -0.22;
    brow.position.set(side * 0.039, 0.132, 0.102);
    head.add(brow);

    // Kulaklar
    const ear = new THREE.Mesh(new THREE.SphereGeometry(0.024, 12, 10), skinMat);
    ear.scale.set(0.45, 0.95, 0.65);
    ear.position.set(side * 0.102, 0.105, -0.005);
    head.add(ear);
  }

  // Organik Saç Stilleri
  if (v.cosmetics.hairStyle !== 'bald') {
    const scalpCap = new THREE.Mesh(
      new THREE.SphereGeometry(0.117, 24, 18, 0, Math.PI * 2, 0, Math.PI * 0.56),
      hairColorMat
    );
    scalpCap.scale.set(0.92, 1.05, 1.0);
    scalpCap.position.set(0, 0.118, -0.006);
    scalpCap.rotation.x = -0.18;
    head.add(scalpCap);

    if (v.cosmetics.hairStyle === 'mullet') {
      // @betonyumruklar Diego Lopes katmanlı mullet perçemleri + ense tutamları
      for (let i = -2; i <= 2; i++) {
        const lock = new THREE.Mesh(new THREE.CapsuleGeometry(0.022, 0.09, 6, 10), hairColorMat);
        lock.position.set(i * 0.028, 0.065, -0.098);
        lock.rotation.x = 0.25;
        head.add(lock);
      }
      const fringe = new THREE.Mesh(new THREE.CapsuleGeometry(0.02, 0.07, 6, 10), hairColorMat);
      fringe.rotation.z = Math.PI / 2;
      fringe.position.set(0, 0.195, 0.065);
      head.add(fringe);
    } else if (v.cosmetics.hairStyle === 'spiky') {
      for (let i = -2; i <= 2; i++) {
        const spike = new THREE.Mesh(new THREE.ConeGeometry(0.026, 0.095, 8), hairColorMat);
        spike.position.set(i * 0.026, 0.235, 0.01 - Math.abs(i) * 0.01);
        spike.rotation.z = i * -0.22;
        spike.rotation.x = -0.2;
        head.add(spike);
      }
    } else if (v.cosmetics.hairStyle === 'braids') {
      for (let i = -2; i <= 2; i++) {
        const braid = new THREE.Mesh(
          new THREE.TorusGeometry(0.115, 0.012, 8, 20, Math.PI * 0.85),
          hairColorMat
        );
        braid.rotation.y = Math.PI / 2;
        braid.rotation.z = 0.25;
        braid.position.set(i * 0.025, 0.12, -0.005);
        head.add(braid);
      }
    }
  }

  // ==========================================================================
  // 4. EKLEMLİ KOLLAR (OMUZ DELTOID -> BICEPS -> DİRSEK -> ÖNKOL -> AÇIK PARMAK ELDİVEN)
  // ==========================================================================
  const buildArm = (side: -1 | 1) => {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.235 * muscleScale, 0.42 * hScale, 0);
    spine.add(shoulder);

    const armSkin = v.cosmetics.tattooStyle === 'full_sleeve' && side === 1 ? tattooMat : skinMat;

    // Yuvarlak Omuz Başı (Deltoid)
    const delt = new THREE.Mesh(new THREE.SphereGeometry(0.082 * muscleScale, 18, 16), armSkin);
    delt.scale.set(0.95, 1.12, 0.95);
    delt.castShadow = true;
    shoulder.add(delt);

    // Üst Kol (Biceps & Triceps)
    const upperArm = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.058 * muscleScale, 0.19 * hScale, 10, 16),
      armSkin
    );
    upperArm.position.set(0, -0.14 * hScale, 0);
    upperArm.castShadow = true;
    shoulder.add(upperArm);

    // Dirsek Eklemi (Gerçek bükülme!)
    const elbow = new THREE.Group();
    elbow.position.set(0, -0.26 * hScale, 0);
    shoulder.add(elbow);

    const forearm = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.048 * muscleScale, 0.18 * hScale, 10, 16),
      armSkin
    );
    forearm.position.set(0, -0.12 * hScale, 0);
    forearm.castShadow = true;
    elbow.add(forearm);

    // Bilek Bandajı (Wrist Tape)
    const wristWrap = new THREE.Mesh(
      new THREE.CylinderGeometry(0.046, 0.045, 0.055, 16),
      tapeMat
    );
    wristWrap.position.set(0, -0.22 * hScale, 0);
    elbow.add(wristWrap);

    // Açık Parmak MMA Eldiveni (Padded Knuckle + Başparmak + Parmak Boğumu)
    const gloveGroup = new THREE.Group();
    gloveGroup.position.set(0, -0.28 * hScale, 0.01);
    elbow.add(gloveGroup);

    const glovePad = new THREE.Mesh(new THREE.SphereGeometry(0.064, 16, 14), gloveLeatherMat);
    glovePad.scale.set(0.88, 1.12, 0.95);
    glovePad.castShadow = true;
    gloveGroup.add(glovePad);

    const wristStrap = new THREE.Mesh(
      new THREE.CylinderGeometry(0.052, 0.052, 0.036, 16),
      accentMat
    );
    wristStrap.position.set(0, 0.048, 0);
    gloveGroup.add(wristStrap);

    const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.02, 0.035, 6, 10), gloveLeatherMat);
    thumb.position.set(side * -0.048, -0.01, 0.03);
    thumb.rotation.z = side * 0.4;
    gloveGroup.add(thumb);

    const fingers = new THREE.Mesh(new THREE.CapsuleGeometry(0.024, 0.042, 6, 10), skinMat);
    fingers.rotation.z = Math.PI / 2;
    fingers.position.set(0, -0.055, 0.018);
    gloveGroup.add(fingers);

    return { shoulder, elbow };
  };

  const leftArmRig = buildArm(-1);
  const rightArmRig = buildArm(1);

  // ==========================================================================
  // 5. EKLEMLİ BACAKLAR (ŞORT PAÇASI -> QUAD -> DİZ -> BALDIR -> ANATOMİK AYAK)
  // ==========================================================================
  const buildLeg = (side: -1 | 1) => {
    const hipJoint = new THREE.Group();
    hipJoint.position.set(side * 0.105 * waistScale, -0.06, 0);
    hips.add(hipJoint);

    // Şort Paçası + Yan Yırtmaç Şeridi
    const shortLeg = new THREE.Mesh(
      new THREE.CylinderGeometry(0.095 * muscleScale, 0.104 * muscleScale, 0.24 * hScale, 20),
      shortsMat
    );
    shortLeg.position.set(0, -0.11 * hScale, 0);
    shortLeg.castShadow = true;
    hipJoint.add(shortLeg);

    const legTrim = new THREE.Mesh(
      new THREE.TorusGeometry(0.102 * muscleScale, 0.01, 8, 22),
      accentMat
    );
    legTrim.rotation.x = Math.PI / 2;
    legTrim.position.set(0, -0.225 * hScale, 0);
    hipJoint.add(legTrim);

    // Üst Bacak (Quadriceps)
    const thigh = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.076 * muscleScale, 0.24 * hScale, 10, 18),
      skinMat
    );
    thigh.position.set(0, -0.25 * hScale, 0);
    thigh.castShadow = true;
    hipJoint.add(thigh);

    // Diz Eklemi (Knee Joint)
    const knee = new THREE.Group();
    knee.position.set(0, -0.42 * hScale, 0);
    hipJoint.add(knee);

    const kneecap = new THREE.Mesh(new THREE.SphereGeometry(0.062 * muscleScale, 14, 12), skinMat);
    kneecap.scale.set(0.92, 1.0, 0.95);
    knee.add(kneecap);

    // Atletik Baldır (Gastrocnemius) & Kaval Kemiği
    const calf = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.062 * muscleScale, 0.19 * hScale, 10, 18),
      skinMat
    );
    calf.position.set(0, -0.16 * hScale, -0.012);
    calf.castShadow = true;
    knee.add(calf);

    const shin = new THREE.Mesh(
      new THREE.CylinderGeometry(0.052 * muscleScale, 0.039, 0.36 * hScale, 16),
      skinMat
    );
    shin.position.set(0, -0.23 * hScale, 0.005);
    shin.castShadow = true;
    knee.add(shin);

    // Ayak Bileği Bandajı (Muay Thai / MMA Ankle Support)
    if (v.cosmetics.shortsStyle === 'muay_web' || v.cosmetics.shortsStyle === 'terracotta_kb') {
      const ankleSupport = new THREE.Mesh(
        new THREE.CylinderGeometry(0.044, 0.045, 0.075, 16),
        accentMat
      );
      ankleSupport.position.set(0, -0.38 * hScale, 0);
      knee.add(ankleSupport);
    }

    // Anatomik Çıplak Ayak (Topuk + Ayak Kemeri + Parmak Tarakları)
    const footGroup = new THREE.Group();
    footGroup.position.set(0, -0.45 * hScale, 0.048);
    knee.add(footGroup);

    const footArch = new THREE.Mesh(new THREE.CapsuleGeometry(0.042, 0.11, 8, 14), skinMat);
    footArch.rotation.x = Math.PI / 2;
    footArch.scale.set(1.05, 1, 0.65);
    footArch.castShadow = true;
    footGroup.add(footArch);

    return { hipJoint, knee };
  };

  const leftLegRig = buildLeg(-1);
  const rightLegRig = buildLeg(1);

  return {
    root,
    hips,
    spine,
    neck,
    head,
    leftShoulder: leftArmRig.shoulder,
    leftElbow: leftArmRig.elbow,
    rightShoulder: rightArmRig.shoulder,
    rightElbow: rightArmRig.elbow,
    leftHip: leftLegRig.hipJoint,
    leftKnee: leftLegRig.knee,
    rightHip: rightLegRig.hipJoint,
    rightKnee: rightLegRig.knee,
  };
}

/**
 * Gerçek çok-eklemli (omuz + dirsek + kalça + diz + omurga) MMA dövüş animasyonları!
 */
export function animateOrganicFighterRig(
  rig: ArticulatedFighterRig,
  v: StageFighterVisual,
  t: number
): void {
  const hScale = v.heightCm / 180;
  const rhythm = Math.sin(t * 4.8);
  const bounce = Math.abs(rhythm) * 0.026;
  const southpawSign = v.stance === 'southpaw' ? -1 : 1;

  // Doğal MMA Gard Duruşu (Bacaklar ayrık, dizler hafif kırık, dirsekler kaburgada, yumruklar çenede!)
  rig.root.position.set(v.xPos ?? 0, 0, 0);
  rig.root.rotation.set(0, v.facing === 1 ? Math.PI * 0.46 : -Math.PI * 0.46, 0);

  rig.hips.position.set(0, 0.92 * hScale + bounce, 0);
  rig.hips.rotation.set(0, southpawSign * -0.35, 0);

  rig.spine.rotation.set(0.12, southpawSign * 0.15, 0);
  rig.head.rotation.set(-0.08, southpawSign * 0.2, 0);

  // Dirsekler bükülü yüksek MMA gardı!
  rig.leftShoulder.rotation.set(-0.62 + rhythm * 0.04, 0.18, -0.22);
  rig.leftElbow.rotation.set(-1.72, 0, 0.15);

  rig.rightShoulder.rotation.set(-0.48 - rhythm * 0.04, -0.22, 0.2);
  rig.rightElbow.rotation.set(-1.95, 0, -0.2);

  // Atletik açık ayak ve bükülü diz duruşu
  rig.leftHip.rotation.set(-0.28, 0, -0.14);
  rig.leftKnee.rotation.set(0.36, 0, 0);

  rig.rightHip.rotation.set(0.24, 0, 0.14);
  rig.rightKnee.rotation.set(0.32, 0, 0);

  switch (v.pose) {
    case 'jab':
      rig.leftShoulder.rotation.set(-1.48, 0.12, 0);
      rig.leftElbow.rotation.set(-0.18, 0, 0);
      rig.spine.rotation.set(0.15, 0.35, 0);
      break;
    case 'cross':
      rig.rightShoulder.rotation.set(-1.52, -0.1, 0);
      rig.rightElbow.rotation.set(-0.12, 0, 0);
      rig.hips.rotation.y = -0.55;
      rig.spine.rotation.set(0.18, -0.45, 0);
      break;
    case 'hook_liver':
      rig.leftShoulder.rotation.set(-1.25, 0.65, -0.55);
      rig.leftElbow.rotation.set(-1.25, 0, 0);
      rig.spine.rotation.set(0.28, 0.52, 0.12);
      break;
    case 'uppercut':
      rig.rightShoulder.rotation.set(-1.95, -0.2, 0.1);
      rig.rightElbow.rotation.set(-0.95, 0, 0);
      rig.spine.rotation.set(-0.18, -0.38, 0);
      break;
    case 'low_kick':
      rig.leftHip.rotation.set(0.1, 0, -0.1);
      rig.rightHip.rotation.set(-0.95, -0.35, 0.45);
      rig.rightKnee.rotation.set(0.22, 0, 0);
      rig.spine.rotation.set(-0.08, -0.35, -0.12);
      break;
    case 'high_kick':
    case 'spinning_kick':
      rig.rightHip.rotation.set(-1.68, -0.3, 0.55);
      rig.rightKnee.rotation.set(0.1, 0, 0);
      rig.spine.rotation.set(
        -0.32,
        v.pose === 'spinning_kick' ? t * 10 : -0.4,
        -0.25
      );
      break;
    case 'clinch_knee':
      rig.leftShoulder.rotation.set(-1.45, 0.25, 0);
      rig.leftElbow.rotation.set(-0.6, 0, 0);
      rig.rightShoulder.rotation.set(-1.45, -0.25, 0);
      rig.rightElbow.rotation.set(-0.6, 0, 0);
      rig.rightHip.rotation.set(-1.55, 0, 0.1);
      rig.rightKnee.rotation.set(1.75, 0, 0);
      break;
    case 'elbow_slash':
      rig.rightShoulder.rotation.set(-1.55, -0.75, 0.85);
      rig.rightElbow.rotation.set(-2.15, 0, 0);
      rig.spine.rotation.set(0.18, -0.58, 0);
      break;
    case 'double_leg':
    case 'suplex_throw':
      rig.hips.position.y = 0.62 * hScale;
      rig.spine.rotation.set(0.85, 0, 0);
      rig.leftHip.rotation.set(-0.85, 0, -0.15);
      rig.leftKnee.rotation.set(1.1, 0, 0);
      rig.leftShoulder.rotation.set(-1.4, 0.2, 0);
      rig.leftElbow.rotation.set(-0.4, 0, 0);
      rig.rightShoulder.rotation.set(-1.4, -0.2, 0);
      rig.rightElbow.rotation.set(-0.4, 0, 0);
      break;
    case 'ground_pound': {
      const punchWave = Math.sin(t * 16);
      rig.hips.position.y = 0.48 * hScale;
      rig.leftHip.rotation.set(-1.1, 0, -0.35);
      rig.leftKnee.rotation.set(1.85, 0, 0);
      rig.rightHip.rotation.set(-1.1, 0, 0.35);
      rig.rightKnee.rotation.set(1.85, 0, 0);
      rig.spine.rotation.set(0.68, punchWave * 0.2, 0);
      rig.rightShoulder.rotation.set(-1.4 + punchWave * 0.55, 0, 0);
      rig.rightElbow.rotation.set(-0.65, 0, 0);
      break;
    }
    case 'submission_lock':
      rig.hips.position.y = 0.24 * hScale;
      rig.hips.rotation.set(-1.15, 0, 0);
      rig.leftHip.rotation.set(-0.9, 0, -0.3);
      rig.leftKnee.rotation.set(1.2, 0, 0);
      rig.rightHip.rotation.set(-1.1, 0, 0.3);
      rig.rightKnee.rotation.set(1.3, 0, 0);
      rig.leftShoulder.rotation.set(-1.35, 0.35, 0);
      rig.rightShoulder.rotation.set(-1.35, -0.35, 0);
      break;
    case 'sprawl_defend':
      rig.hips.position.y = 0.55 * hScale;
      rig.spine.rotation.set(0.55, 0, 0);
      rig.leftHip.rotation.set(0.68, 0, -0.2);
      rig.leftKnee.rotation.set(0.15, 0, 0);
      rig.rightHip.rotation.set(0.68, 0, 0.2);
      rig.rightKnee.rotation.set(0.15, 0, 0);
      break;
    case 'high_guard':
      rig.leftShoulder.rotation.set(-1.05, 0.32, -0.1);
      rig.leftElbow.rotation.set(-2.05, 0, 0.2);
      rig.rightShoulder.rotation.set(-1.05, -0.32, 0.1);
      rig.rightElbow.rotation.set(-2.05, 0, -0.2);
      break;
    case 'hit_stagger':
      rig.spine.rotation.set(-0.36, 0.25, -0.18);
      rig.head.rotation.set(-0.42, 0.35, 0);
      rig.leftShoulder.rotation.set(-0.3, 0.3, -0.5);
      break;
    case 'knocked_down':
      rig.hips.position.y = 0.14;
      rig.hips.rotation.set(-1.52, 0, 0);
      rig.spine.rotation.set(0, 0, 0);
      rig.leftShoulder.rotation.set(-0.2, 0, -0.85);
      rig.leftElbow.rotation.set(-0.4, 0, 0);
      rig.rightShoulder.rotation.set(-0.2, 0, 0.85);
      rig.rightElbow.rotation.set(-0.4, 0, 0);
      rig.leftKnee.rotation.set(0.25, 0, 0);
      rig.rightKnee.rotation.set(0.15, 0, 0);
      break;
    case 'victory':
      rig.spine.rotation.set(-0.12, 0, 0);
      rig.leftShoulder.rotation.set(-2.85, 0, -0.32);
      rig.leftElbow.rotation.set(-0.35, 0, 0);
      rig.rightShoulder.rotation.set(-2.85, 0, 0.32);
      rig.rightElbow.rotation.set(-0.35, 0, 0);
      break;
    default:
      break;
  }
}
