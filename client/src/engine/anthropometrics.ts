// ============================================================================
// DFC ANTHROPOMETRICS & BIOMECHANICS ENGINE (Synced 1:1 with C++20 dfc_physics.dll & Go)
// - Boy -> Orantılı İskelet Kilosu & Uzanma Mesafesi (Reach)
// - Kardiyo -> Yağ Yakımı / Zayıflama + Yüksek Hareket Kabiliyeti (Mobility) & Hız
// - Aşırı Kas (>43%) -> Yüksek Güç ama Hareket Kabiliyeti Düşüşü, Yavaşlama & O2 Vergisi!
// ============================================================================
import type { FighterProfile } from '../types/game';

export const MIN_HEIGHT_CM = 160;
export const MAX_HEIGHT_CM = 208;

export function calculateProportionalWeight(heightCm: number): number {
  const clampedH = Math.min(MAX_HEIGHT_CM, Math.max(MIN_HEIGHT_CM, Math.round(heightCm)));
  const meters = clampedH / 100;
  return Number((23.35 * meters * meters).toFixed(1));
}

export function calculateProportionalReach(heightCm: number): number {
  const clampedH = Math.min(MAX_HEIGHT_CM, Math.max(MIN_HEIGHT_CM, Math.round(heightCm)));
  return Math.round((clampedH * 1025) / 1000);
}

export function calculateDynamicWeight(
  naturalWeightKg: number,
  musclePct: number,
  bodyFatPct: number
): number {
  const muscleDeltaKg = (musclePct - 38.0) * (naturalWeightKg * 0.0135);
  const fatDeltaKg = (bodyFatPct - 14.0) * (naturalWeightKg * 0.0125);
  const raw = naturalWeightKg + muscleDeltaKg + fatDeltaKg;
  return Number(Math.min(140, Math.max(50, raw)).toFixed(1));
}

export interface WeightClassInfo {
  id: string;
  nameTr: string;
  limitKg: number;
}

export const WEIGHT_CLASSES: WeightClassInfo[] = [
  { id: 'flyweight', nameTr: 'Sinek Sıklet', limitKg: 56.7 },
  { id: 'bantamweight', nameTr: 'Horoz Sıklet', limitKg: 61.2 },
  { id: 'featherweight', nameTr: 'Tüy Sıklet', limitKg: 65.8 },
  { id: 'lightweight', nameTr: 'Hafif Sıklet', limitKg: 70.3 },
  { id: 'welterweight', nameTr: 'Yarı Orta Sıklet', limitKg: 77.1 },
  { id: 'middleweight', nameTr: 'Orta Sıklet', limitKg: 83.9 },
  { id: 'light_heavyweight', nameTr: 'Yarı Ağır Sıklet', limitKg: 93.0 },
  { id: 'heavyweight', nameTr: 'Ağır Sıklet', limitKg: 120.2 },
  { id: 'super_heavy', nameTr: 'Süper Ağır Sıklet', limitKg: 145.0 },
];

export function getWeightClass(weightKg: number): WeightClassInfo {
  for (const wc of WEIGHT_CLASSES) {
    if (weightKg <= wc.limitKg) return wc;
  }
  return WEIGHT_CLASSES[WEIGHT_CLASSES.length - 1];
}

export interface BiomechanicalModifiers {
  strikePowerMult: number;     // Kas kütlesinden gelen nakavt gücü
  grappleForceMult: number;    // Güreş & klinç baskı kuvveti
  mobilityScore: number;       // 18..100: Kardiyo artırır, aşırı kas (>43%) düşürür!
  movementSpeedMult: number;   // Ayak hızı & kaçış çevikliği
  animSpeedMult: number;       // Blender 3D animasyon hızı (ağır kaslı dövüşçü daha yavaş sallanır!)
  o2DrainMult: number;         // Kas-Oksijen Vergisi
  chinDurabilityMult: number;  // Diyet / su kesimi çene etkisi
  reflexReactionMult: number;  // Dinlenme & CNS refleks formu
  reachAdvantageBonus: number; // Uzanma mesafesi avantajı
  hitstopFrames: number;       // Ağır vuruş Spider-Verse duraksama süresi (3..6 kare)
  injuryRiskPct: number;       // Sakatlık riski (%)
  bodyArchetypeTr: string;     // Kısa atletik profil etiketi
  conditionSummaryTr: string[];
}

export function evaluateBiomechanics(
  fighter: Pick<
    FighterProfile,
    'heightCm' | 'naturalWeightKg' | 'weightKg' | 'reachCm' | 'musclePct' | 'bodyFatPct' | 'restPct' | 'cnsFatigue'
  > & { stats?: { cardio?: number; speed?: number } },
  opponentReachCm = 180
): BiomechanicalModifiers {
  const notes: string[] = [];
  const cardioStat = fighter.stats?.cardio ?? 45;
  const speedStat = fighter.stats?.speed ?? 45;

  const muscleDiff = fighter.musclePct - 38;
  const excessMuscle = Math.max(0, fighter.musclePct - 43);
  const excessFat = Math.max(0, fighter.bodyFatPct - 14.5);
  const leanBonus = Math.max(0, 14.0 - fighter.bodyFatPct) * 0.8;
  const activeInjuries = (fighter as Partial<FighterProfile>).injuries ?? [];
  const ageYears = (fighter as Partial<FighterProfile>).ageYears ?? 24;

  // Yaş (>33) ve aktif maç yarası cezaları
  const ageDecline = Math.max(0, ageYears - 33) * 0.015;
  const headInjuryPenalty = activeInjuries.filter((i) => i.zone === 'head').reduce((s, i) => s + (i.severity === 'severe' ? 0.14 : i.severity === 'moderate' ? 0.09 : 0.05), 0);
  const bodyInjuryPenalty = activeInjuries.filter((i) => i.zone === 'body').reduce((s, i) => s + (i.severity === 'severe' ? 0.18 : 0.10), 0);
  const legInjuryPenalty = activeInjuries.filter((i) => i.zone === 'legs').reduce((s, i) => s + (i.severity === 'severe' ? 16 : 9), 0);
  const shoulderInjuryPenalty = activeInjuries.filter((i) => i.zone === 'shoulder').reduce((s, i) => s + (i.severity === 'severe' ? 0.14 : 0.08), 0);

  // 1. Güç ve Oksijen Vergisi (C++ dfc_physics.cpp ile birebir eşleşir)
  const strikePowerMult = Number(Math.min(1.42, Math.max(0.68, 1 + muscleDiff * 0.017 - shoulderInjuryPenalty)).toFixed(3));
  const grappleForceMult = Number(
    Math.min(1.45, Math.max(0.68, 1 + muscleDiff * 0.018 + (fighter.weightKg - 75) * 0.0025 - shoulderInjuryPenalty)).toFixed(3)
  );
  const o2DrainMult = Number(
    Math.min(
      1.95,
      Math.max(
        0.74,
        1 + Math.max(0, muscleDiff) * 0.025 + excessMuscle * 0.018 + excessFat * 0.015 + bodyInjuryPenalty - (cardioStat - 40) * 0.003
      )
    ).toFixed(3)
  );

  // 2. HAREKET KABİLİYETİ (MOBILITY): Kardiyo + İnce Fizik artırır; AŞIRI KAS (>43%) ve Yağ DÜŞÜRÜR!
  const cardioGain = (cardioStat - 35) * 0.38 + (speedStat - 35) * 0.32;
  const bulkStiffness = excessMuscle * 3.15 + excessFat * 2.1;
  const restPenalty = Math.max(0, 60 - fighter.restPct) * 0.35;
  const mobilityScore = Math.round(
    Math.min(100, Math.max(16, 72 + cardioGain + leanBonus - bulkStiffness - restPenalty - legInjuryPenalty))
  );

  const movementSpeedMult = Number(
    Math.min(1.32, Math.max(0.65, 0.66 + (mobilityScore / 100) * 0.62)).toFixed(3)
  );
  const animSpeedMult = Number(
    Math.min(1.24, Math.max(0.7, 0.74 + (mobilityScore / 100) * 0.48 - excessMuscle * 0.012)).toFixed(3)
  );

  if (excessMuscle >= 3) {
    notes.push(
      `Ağır Kas Kütlesi (%${fighter.musclePct.toFixed(1)}): Vuruş gücü zirvede, ancak Hareket Kabiliyeti (${mobilityScore}/100) düştü ve vuruşlar yavaşladı!`
    );
  } else if (fighter.bodyFatPct <= 10.5 && cardioStat >= 50) {
    notes.push(
      `Keskin Kardiyo Fiziği: Karakter inceldi (${fighter.weightKg} kg), Hareket Kabiliyeti (${mobilityScore}/100) ve kaçış hızı çok yüksek!`
    );
  }

  // 3. Diyet / Kilo Kesimi Çene Etkisi
  const weightCutRatio =
    fighter.naturalWeightKg > 1
      ? (fighter.naturalWeightKg - fighter.weightKg) / fighter.naturalWeightKg
      : 0;
  let chinDurabilityMult = 1.0;
  if (weightCutRatio > 0.08 || fighter.bodyFatPct < 7.5) {
    chinDurabilityMult -= 0.17;
    notes.push('Ağır Zayıflama / Su Kesimi: Alt sıklet hızı kazanıldı ama Çene Dayanıklılığı zayıfladı (-%17)!');
  } else if (fighter.bodyFatPct >= 11.5 && fighter.bodyFatPct <= 16.5) {
    chinDurabilityMult += 0.05;
  }

  // 4. Dinlenme & CNS Yorgunluğu
  let reflexReactionMult = 1.0;
  if (fighter.restPct < 60) {
    const restDeficit = (60 - fighter.restPct) / 60;
    reflexReactionMult -= restDeficit * 0.25;
    chinDurabilityMult -= restDeficit * 0.1;
    notes.push('Yetersiz Dinlenme: Refleksler yavaşladı, sakatlık riski arttı!');
  } else if (fighter.restPct >= 90 && fighter.cnsFatigue <= 20) {
    reflexReactionMult += 0.08;
  }
  if (fighter.cnsFatigue >= 58) {
    reflexReactionMult -= 0.14;
    notes.push('Sürantrene (CNS Yorgunluğu): Acil toparlanma gerekiyor.');
  }

  const injuryRiskPct = Math.min(
    72,
    Math.max(2, Math.round((100 - fighter.restPct) * 0.35 + fighter.cnsFatigue * 0.46 + excessMuscle * 0.6))
  );

  const reachDiff = fighter.reachCm - opponentReachCm;
  const reachAdvantageBonus = Number((reachDiff * 0.004).toFixed(3));
  const hitstopFrames = strikePowerMult >= 1.18 ? 6 : strikePowerMult >= 1.05 ? 4 : 3;

  let bodyArchetypeTr = 'Dengeli MMA Atleti';
  if (fighter.musclePct >= 46.5) bodyArchetypeTr = 'Ağır Kaslı Tank (Yavaş & Yıkıcı)';
  else if (fighter.bodyFatPct <= 10.5 && mobilityScore >= 82) bodyArchetypeTr = 'Hızlı Kardiyo Avcısı (İnce & Çevik)';
  else if (fighter.bodyFatPct >= 20) bodyArchetypeTr = 'Ağır Siklet Kütle (Düşük Çeviklik)';

  if (activeInjuries.length > 0) {
    notes.push(`Aktif Maç Yarası (${activeInjuries.length}): İyileşme süresi tamamlanmadan tam performans verilemiyor.`);
  }

  return {
    strikePowerMult,
    grappleForceMult,
    mobilityScore,
    movementSpeedMult,
    animSpeedMult,
    o2DrainMult,
    chinDurabilityMult: Number(Math.max(0.60, Math.min(1.2, chinDurabilityMult - headInjuryPenalty - ageDecline)).toFixed(3)),
    reflexReactionMult: Number(Math.max(0.62, Math.min(1.2, reflexReactionMult - ageDecline * 0.7)).toFixed(3)),
    reachAdvantageBonus,
    hitstopFrames,
    injuryRiskPct,
    bodyArchetypeTr,
    conditionSummaryTr: notes.length > 0 ? notes : ['Optimal Denge: Güç, çeviklik ve nefes kapasitesi uyumlu.'],
  };
}

/**
 * C++20 `dfc_compute_grapple_exertion_mult` ve Go `ComputeGrappleExertionMult` ile birebir uyumlu:
 * Dinlenmemiş, aşırı kaslı (%44+) veya obez/yüksek yağlı dövüşçü güreş ve klinçte nefesini çok hızlı yakar!
 */
export function computeGrappleExertionMultiplier(
  fighter: Pick<FighterProfile, 'restPct' | 'cnsFatigue' | 'musclePct' | 'bodyFatPct' | 'weightKg' | 'naturalWeightKg'>
): number {
  let mult = 1.0;
  if (fighter.restPct < 70) {
    mult += ((70 - fighter.restPct) / 70) * 0.72;
  }
  if (fighter.cnsFatigue > 42) {
    mult += ((fighter.cnsFatigue - 42) / 58) * 0.45;
  }
  if (fighter.musclePct > 44) {
    mult += (fighter.musclePct - 44) * 0.055;
  }
  if (fighter.bodyFatPct > 19.5) {
    mult += (fighter.bodyFatPct - 19.5) * 0.065;
  }
  const natKg = Math.max(52, fighter.naturalWeightKg);
  const weightOverRatio = (fighter.weightKg - natKg) / natKg;
  if (weightOverRatio > 0.08) {
    mult += (weightOverRatio - 0.08) * 1.45;
  }
  return Number(Math.min(2.65, Math.max(0.92, mult)).toFixed(3));
}
