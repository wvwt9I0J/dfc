// ============================================================================
// DFC AUTONOMOUS MMA AI FIGHT SIMULATOR ENGINE
// Oyuncu yumruk atmaz, KOÇTUR! Dövüşçüler açılan tüm skiller, kas-oksijen vergisi,
// diyet/çene dayanıklılığı, dinlenme/refleks ve Koç Köşe Taktiklerine göre dövüşür.
// ============================================================================
import { SKILL_NODES } from '../data/martialArts';
import {
  calculateProportionalReach,
  calculateProportionalWeight,
  computeGrappleExertionMultiplier,
  evaluateBiomechanics,
} from './anthropometrics';
import type {
  BetweenRoundActionId,
  CombatFighterRuntime,
  CornerTacticId,
  EffortIntensityMode,
  FightEventLog,
  FighterProfile,
  OpponentFighter,
  OrganizationTier,
  SkillNode,
} from '../types/game';

export type MoveCategoryTag = 'striking' | 'kick' | 'grappling' | 'clinch';

export interface FightMatchState {
  round: number;
  maxRounds: number;
  clockSec: number; // 0 -> 300 (5:00 MMA raundu)
  phase: 'fighting' | 'round_break' | 'finished';
  rangeState: 'standup' | 'clinch' | 'ground';
  topController: 'player' | 'opponent' | null;
  player: CombatFighterRuntime;
  opponent: CombatFighterRuntime;
  activeTactic: CornerTacticId;
  effortMode: EffortIntensityMode;
  extraEffortTicksUsed: number;
  tacticCooldownTicks: number;
  opponentOrgTier: OrganizationTier;
  recentPlayerCategories: MoveCategoryTag[];
  adaptiveCounterCount: number;
  latestBanner: string;
  logs: FightEventLog[];
  winner?: 'player' | 'opponent';
  finishMethod?: 'KO/TKO' | 'SUBMISSION' | 'DECISION';
}

function classifySkillCategory(skill: SkillNode): MoveCategoryTag {
  if (skill.aiEffect.range === 'ground' || skill.aiEffect.takedownChance || skill.aiEffect.submissionChance) {
    return 'grappling';
  }
  if (skill.aiEffect.range === 'clinch') return 'clinch';
  if (
    skill.aiEffect.pose === 'low_kick' ||
    skill.aiEffect.pose === 'high_kick' ||
    skill.aiEffect.pose === 'spinning_kick'
  ) {
    return 'kick';
  }
  return 'striking';
}

function getFighterSkillPool(skillIds: string[]): SkillNode[] {
  const found = skillIds
    .map((id) => SKILL_NODES.find((s) => s.id === id))
    .filter((s): s is SkillNode => Boolean(s));
  if (found.length === 0) {
    return [SKILL_NODES[0]];
  }
  return found;
}

export function opponentToProfile(opp: OpponentFighter): FighterProfile {
  return {
    id: opp.id,
    name: opp.name,
    nickname: opp.nickname,
    stance: opp.stance,
    heightCm: opp.heightCm,
    naturalWeightKg: calculateProportionalWeight(opp.heightCm),
    weightKg: opp.weightKg,
    reachCm: calculateProportionalReach(opp.heightCm),
    musclePct: opp.musclePct,
    bodyFatPct: opp.bodyFatPct,
    restPct: 96,
    cnsFatigue: 8,
    activeDiet: 'balanced_clean',
    skillPoints: 0,
    skillMasteryXp: 0,
    unlockedSkills: opp.unlockedSkills,
    stats: opp.stats,
    cosmetics: opp.cosmetics,
  };
}

export function createInitialFightState(
  playerProfile: FighterProfile,
  oppProfile: FighterProfile,
  isTitleFight: boolean,
  opponentOrgTier: OrganizationTier = 1,
  ringRustActive = false
): FightMatchState {
  const pBio = evaluateBiomechanics(playerProfile, oppProfile.reachCm);
  const oBio = evaluateBiomechanics(oppProfile, playerProfile.reachCm);
  const pGrappleExert = computeGrappleExertionMultiplier(playerProfile);
  const oGrappleExert = computeGrappleExertionMultiplier(oppProfile);

  const pMaxHp = Math.round((95 + playerProfile.stats.chin * 0.75) * pBio.chinDurabilityMult);
  const oMaxHp = Math.round((95 + oppProfile.stats.chin * 0.75) * oBio.chinDurabilityMult);

  const pMaxStam = Math.round(
    (85 + playerProfile.stats.cardio * 0.85) * (0.65 + (playerProfile.restPct / 100) * 0.35)
  );
  const oMaxStam = Math.round((85 + oppProfile.stats.cardio * 0.85) * 0.98);

  return {
    round: 1,
    maxRounds: isTitleFight ? 5 : 3,
    clockSec: 0,
    phase: 'fighting',
    rangeState: 'standup',
    topController: null,
    activeTactic: 'balanced',
    effortMode: 'normal',
    extraEffortTicksUsed: 0,
    tacticCooldownTicks: 0,
    opponentOrgTier,
    recentPlayerCategories: [],
    adaptiveCounterCount: 0,
    latestBanner: ringRustActive ? 'RAUND 1 // PASLANMA RİSKİ AKTİF!' : 'RAUND 1 // KAFES KAPANDI!',
    player: {
      name: playerProfile.name,
      nickname: playerProfile.nickname,
      hp: pMaxHp,
      maxHp: pMaxHp,
      headHealth: 100,
      bodyHealth: 100,
      legHealth: 100,
      stamina: pMaxStam,
      maxStamina: pMaxStam,
      pose: 'idle',
      xPos: -0.95,
      isGrounded: false,
      subProgress: 0,
      critFocusBonus: 0,
      roundsScore: [],
      liveWounds: [],
      bruiseLevel: 0,
      cutLevel: 0,
      grappleExertionMult: pGrappleExert,
      ringRustActive,
    },
    opponent: {
      name: oppProfile.name,
      nickname: oppProfile.nickname,
      hp: oMaxHp,
      maxHp: oMaxHp,
      headHealth: 100,
      bodyHealth: 100,
      legHealth: 100,
      stamina: oMaxStam,
      maxStamina: oMaxStam,
      pose: 'idle',
      xPos: 0.95,
      isGrounded: false,
      subProgress: 0,
      critFocusBonus: 0,
      roundsScore: [],
      liveWounds: [],
      bruiseLevel: 0,
      cutLevel: 0,
      grappleExertionMult: oGrappleExert,
      ringRustActive: false,
    },
    logs: [
      {
        id: 'init-0',
        round: 1,
        clockSec: 0,
        actor: 'referee',
        bannerTag: 'MAÇ BAŞLADI',
        text: `Hakem elini indirdi! ${playerProfile.name} vs ${oppProfile.name} kafes ortasında buluşuyor!`,
      },
    ],
  };
}

function formatClock(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = String(sec % 60).padStart(2, '0');
  return `${m}:${s}`;
}

function chooseWeightedSkill(
  pool: SkillNode[],
  range: 'standup' | 'clinch' | 'ground',
  tactic: CornerTacticId,
  rng: () => number
): SkillNode {
  const candidates = pool.filter((s) => {
    if (range === 'ground') return s.aiEffect.range === 'ground';
    if (range === 'clinch') return s.aiEffect.range === 'clinch' || s.aiEffect.range === 'standup';
    return s.aiEffect.range === 'standup' || s.aiEffect.range === 'clinch';
  });

  const usable = candidates.length > 0 ? candidates : pool;

  const weights = usable.map((node) => {
    let w = node.aiEffect.triggerWeight;
    if (tactic === 'blitz_ko' && node.aiEffect.knockdownChance) w *= 1.85;
    if (tactic === 'chop_legs' && node.aiEffect.legDamageBonus) w *= 2.4;
    if (tactic === 'cage_wrestle' && (node.aiEffect.takedownChance || node.art === 'wrestling' || node.art === 'sambo')) {
      w *= 2.2;
    }
    if (tactic === 'counter_guard' && (node.aiEffect.defenseBonus || node.aiEffect.counterBonus)) {
      w *= 2.1;
    }
    return Math.max(1, w);
  });

  const total = weights.reduce((a, b) => a + b, 0);
  let pick = rng() * total;
  for (let i = 0; i < usable.length; i++) {
    pick -= weights[i];
    if (pick <= 0) return usable[i];
  }
  return usable[usable.length - 1];
}

function computePowerComposite(profile: FighterProfile): number {
  const s = profile.stats;
  return (s.striking + s.grappling + s.wrestling + s.cardio + s.chin + s.speed) / 6 + profile.unlockedSkills.length * 1.8;
}

export interface ExtraEffortEval {
  accuracyBonus: number;
  damageMult: number;
  staminaBurnMult: number;
  counterExposureMult: number;
}

/** Rakibe göre ölçeklenen Koç Ekstra Efor mekaniği (C++ dfc_evaluate_extra_effort ile aynı) */
export function evaluateExtraEffortForMatch(
  playerProfile: FighterProfile,
  oppProfile: FighterProfile,
  playerStaminaRatio: number,
  isGrappling: boolean,
  mode: EffortIntensityMode
): ExtraEffortEval {
  if (mode === 'conserve') {
    return { accuracyBonus: -0.05, damageMult: 0.86, staminaBurnMult: 0.68, counterExposureMult: 0.88 };
  }
  if (mode === 'normal' || playerStaminaRatio < 0.22) {
    return { accuracyBonus: 0, damageMult: 1.0, staminaBurnMult: 1.0, counterExposureMult: 1.0 };
  }
  const pPower = computePowerComposite(playerProfile);
  const oPower = Math.max(15, computePowerComposite(oppProfile));
  const gapRatio = Math.min(1.35, Math.max(0.45, pPower / oPower));
  const staminaScale = Math.min(1.0, Math.max(0.25, (playerStaminaRatio - 0.18) / 0.55));
  return {
    accuracyBonus: Number((0.095 * gapRatio * staminaScale).toFixed(4)),
    damageMult: Number((1.0 + 0.24 * gapRatio * staminaScale).toFixed(4)),
    staminaBurnMult: isGrappling ? 2.25 : 1.85,
    counterExposureMult: 1.38,
  };
}

export function setFightEffortMode(state: FightMatchState, mode: EffortIntensityMode): FightMatchState {
  if (mode === 'extra_effort' && state.player.stamina / Math.max(1, state.player.maxStamina) < 0.22) {
    return {
      ...state,
      effortMode: 'normal',
      latestBanner: 'NEFES TÜKENDİ — EKSTRA EFOR AÇILAMIYOR!',
    };
  }
  return {
    ...state,
    effortMode: mode,
    latestBanner:
      mode === 'extra_effort'
        ? 'KOÇ EMİR VERDİ: EKSTRA EFOR! (Yüksek O2 Riski)'
        : mode === 'conserve'
          ? 'EKONOMİK TEMPO: NEFES KORUNUYOR'
          : 'NORMAL KAFES TEMPOSU',
  };
}

/**
 * Tek bir simülasyon adımı (her adım ~12 saniye maç içi aksiyonu temsil eder).
 */
export function stepFightTick(
  state: FightMatchState,
  playerProfile: FighterProfile,
  oppProfile: FighterProfile,
  rng: () => number = Math.random
): FightMatchState {
  if (state.phase !== 'fighting') return state;

  const nextClock = Math.min(300, state.clockSec + 12);
  const pBio = evaluateBiomechanics(playerProfile, oppProfile.reachCm);
  const oBio = evaluateBiomechanics(oppProfile, playerProfile.reachCm);

  const pSkills = getFighterSkillPool(playerProfile.unlockedSkills);
  const oSkills = getFighterSkillPool(oppProfile.unlockedSkills);

  const p = { ...state.player, roundsScore: [...state.player.roundsScore], liveWounds: [...(state.player.liveWounds ?? [])] };
  const o = { ...state.opponent, roundsScore: [...state.opponent.roundsScore], liveWounds: [...(state.opponent.liveWounds ?? [])] };
  const logs = [...state.logs];
  let rangeState = state.rangeState;
  let topController = state.topController;
  let latestBanner = state.latestBanner;
  let effortMode: EffortIntensityMode = state.effortMode ?? 'normal';
  let extraEffortTicksUsed = state.extraEffortTicksUsed ?? 0;

  // Stamina %22 altına düşerse EKSTRA EFOR otomatik kapanır!
  const pRawStamRatio = p.stamina / Math.max(1, p.maxStamina);
  if (effortMode === 'extra_effort' && pRawStamRatio < 0.22) {
    effortMode = 'normal';
    logs.unshift({
      id: `efdrop-${state.round}-${nextClock}`,
      round: state.round,
      clockSec: nextClock,
      actor: 'coach',
      text: `${p.name} nefessiz kaldı (%${Math.round(pRawStamRatio * 100)} Stamina) — Ekstra Efor otomatik durduruldu!`,
    });
  }
  if (effortMode === 'extra_effort') {
    extraEffortTicksUsed += 1;
  }

  const isGrapplingNow = rangeState === 'clinch' || rangeState === 'ground';
  const effortEval = evaluateExtraEffortForMatch(playerProfile, oppProfile, pRawStamRatio, isGrapplingNow, effortMode);
  const rustPenaltyR1 = state.round === 1 && p.ringRustActive ? 0.08 : 0.0;

  // Bacak hasarı hızı düşürür!
  const pLegFactor = p.legHealth < 45 ? 0.78 : 1.0;
  const oLegFactor = o.legHealth < 45 ? 0.78 : 1.0;

  // Stamina yüzdesi hızı ve vuruş gücünü etkiler!
  const pStamRatio = Math.max(0.32, p.stamina / p.maxStamina);
  const oStamRatio = Math.max(0.32, o.stamina / o.maxStamina);

  // Hangi taraf inisiyatif alıyor?
  const pInitScore =
    playerProfile.stats.speed * pBio.movementSpeedMult * pBio.reflexReactionMult * pLegFactor * pStamRatio +
    (state.activeTactic === 'blitz_ko' ? 12 : 0) +
    rng() * 26;
  const oInitScore =
    oppProfile.stats.speed * oBio.movementSpeedMult * oBio.reflexReactionMult * oLegFactor * oStamRatio +
    rng() * 26;

  const attackerIsPlayer = pInitScore >= oInitScore;
  const atkRuntime = attackerIsPlayer ? p : o;
  const defRuntime = attackerIsPlayer ? o : p;
  const atkProfile = attackerIsPlayer ? playerProfile : oppProfile;
  const defProfile = attackerIsPlayer ? oppProfile : playerProfile;
  const atkBio = attackerIsPlayer ? pBio : oBio;
  const defBio = attackerIsPlayer ? oBio : pBio;
  const atkPool = attackerIsPlayer ? pSkills : oSkills;
  const defPool = attackerIsPlayer ? oSkills : pSkills;
  const atkTactic: CornerTacticId = attackerIsPlayer ? state.activeTactic : 'balanced';

  const chosenSkill = chooseWeightedSkill(atkPool, rangeState, atkTactic, rng);
  const moveCategory = classifySkillCategory(chosenSkill);

  // Adaptif Rakip Yapay Zekâsı (2. ve 3. Lig): Oyuncu aynı stili arka arkaya spamlarsa rakip okur ve kontra uygular!
  let nextRecentCats = state.recentPlayerCategories ?? [];
  let nextAdaptiveCount = state.adaptiveCounterCount ?? 0;
  let adaptiveDefenseBoost = 0;

  if (attackerIsPlayer) {
    const repeatedCount = nextRecentCats.filter((c) => c === moveCategory).length;
    nextRecentCats = [...nextRecentCats, moveCategory].slice(-3);

    if ((state.opponentOrgTier ?? 1) >= 2 && repeatedCount >= 2) {
      adaptiveDefenseBoost = state.opponentOrgTier === 3 ? 0.18 : 0.12;
      nextAdaptiveCount += 1;
      const counterCounterPose =
        moveCategory === 'grappling' || moveCategory === 'clinch' ? 'sprawl_defend' : 'double_leg';
      if (rng() < (state.opponentOrgTier === 3 ? 0.42 : 0.28)) {
        // Rakip ritmi okudu ve anında karşı hamleye geçti!
        p.pose = 'hit_stagger';
        o.pose = counterCounterPose;
        const counterDmg = state.opponentOrgTier === 3 ? 11 : 8;
        p.hp = Math.max(1, p.hp - counterDmg);
        if (counterCounterPose === 'double_leg' && rangeState === 'standup') {
          rangeState = 'ground';
          topController = 'opponent';
          p.isGrounded = true;
          o.isGrounded = true;
        }
        latestBanner = `ADAPTİF KONTRA! | ${formatClock(nextClock)}`;
        logs.unshift({
          id: `adp-${state.round}-${nextClock}-${nextAdaptiveCount}`,
          round: state.round,
          clockSec: nextClock,
          actor: 'opponent',
          bannerTag: latestBanner,
          text: `${oppProfile.name} tekrarlanan ${
            moveCategory === 'grappling' ? 'güreş' : 'ayakta vuruş'
          } ritmini çözdü ve adaptif kontrayla (-${counterDmg} HP) cezalandırdı! Köşe taktiğini değiştir!`,
          isCritical: true,
        });
        return {
          ...state,
          clockSec: nextClock,
          rangeState,
          topController,
          player: p,
          opponent: o,
          recentPlayerCategories: nextRecentCats,
          adaptiveCounterCount: nextAdaptiveCount,
          tacticCooldownTicks: Math.max(0, state.tacticCooldownTicks - 1),
          latestBanner,
          logs: logs.slice(0, 40),
        };
      }
    }
  }

  // Kas-Oksijen Vergisi + Güreş/Klinç Yorgunluk Çarpanı + Koç Ekstra Efor Yakımı!
  const isGrappleAction =
    rangeState === 'clinch' ||
    rangeState === 'ground' ||
    moveCategory === 'grappling' ||
    moveCategory === 'clinch';
  const grappleExert = isGrappleAction
    ? (atkRuntime.grappleExertionMult ?? computeGrappleExertionMultiplier(atkProfile))
    : 1.0;
  const effortBurn = attackerIsPlayer ? effortEval.staminaBurnMult : 1.0;
  const stamBurn = Math.round(chosenSkill.aiEffect.staminaCost * atkBio.o2DrainMult * grappleExert * effortBurn);
  atkRuntime.stamina = Math.max(4, atkRuntime.stamina - stamBurn);
  // Savunan hafif nefeslenir
  defRuntime.stamina = Math.min(defRuntime.maxStamina, defRuntime.stamina + 3);

  // Savunanın ilgili menzildeki pasif savunma bonusları
  const passiveDefBonus = defPool.reduce((acc, s) => acc + (s.aiEffect.defenseBonus ?? 0) * 0.35, 0);
  const tacticDefMod =
    !attackerIsPlayer && state.activeTactic === 'counter_guard'
      ? 0.16
      : !attackerIsPlayer && state.activeTactic === 'blitz_ko'
        ? -0.1
        : 0;

  const playerAccuracyShift = attackerIsPlayer
    ? effortEval.accuracyBonus - rustPenaltyR1
    : (effortMode === 'extra_effort' ? 0.12 : 0) + (effortEval.counterExposureMult > 1.2 ? 0.06 : 0);

  const baseAccuracy =
    0.54 +
    (atkProfile.stats.striking - defProfile.stats.speed * 0.7) * 0.004 +
    atkBio.reachAdvantageBonus +
    atkRuntime.critFocusBonus +
    playerAccuracyShift -
    Math.min(0.28, passiveDefBonus) -
    tacticDefMod -
    adaptiveDefenseBoost;

  const hitLanded = rng() < Math.min(0.88, Math.max(0.22, baseAccuracy));

  if (hitLanded) {
    atkRuntime.pose = chosenSkill.aiEffect.pose;
    defRuntime.pose = 'hit_stagger';

    // Mesafe güncellemesi
    if (chosenSkill.aiEffect.range === 'clinch' && rangeState === 'standup') {
      rangeState = 'clinch';
      p.xPos = -0.42;
      o.xPos = 0.42;
    }

    // Yere Alma (Takedown) Kontrolü
    if (chosenSkill.aiEffect.takedownChance && rangeState !== 'ground') {
      const tdProb =
        chosenSkill.aiEffect.takedownChance +
        (atkProfile.stats.wrestling * atkBio.grappleForceMult - defProfile.stats.wrestling) * 0.005;

      // Savunanın Giyotin Tuzağı var mı?
      const hasGuillotine = defPool.some((s) => s.id === 'bjj_guillotine');
      if (hasGuillotine && rng() < 0.18 && defProfile.stats.grappling > atkProfile.stats.grappling) {
        rangeState = 'ground';
        topController = attackerIsPlayer ? 'opponent' : 'player';
        defRuntime.pose = 'submission_lock';
        atkRuntime.hp = Math.max(1, atkRuntime.hp - 14);
        latestBanner = `GİYOTİN KONTRASI! | ${formatClock(nextClock)}`;
        logs.unshift({
          id: `ev-${state.round}-${nextClock}`,
          round: state.round,
          clockSec: nextClock,
          actor: attackerIsPlayer ? 'opponent' : 'player',
          bannerTag: latestBanner,
          text: `${atkProfile.name} bacaklara daldı ama ${defProfile.name} havada GİYOTİN BOĞMA kilitledi!`,
          isCritical: true,
        });
      } else if (rng() < Math.min(0.75, Math.max(0.15, tdProb))) {
        rangeState = 'ground';
        topController = attackerIsPlayer ? 'player' : 'opponent';
        p.isGrounded = true;
        o.isGrounded = true;
        p.xPos = -0.28;
        o.xPos = 0.28;
        latestBanner = `YERDE! ${formatClock(nextClock)}`;
        logs.unshift({
          id: `ev-${state.round}-${nextClock}`,
          round: state.round,
          clockSec: nextClock,
          actor: attackerIsPlayer ? 'player' : 'opponent',
          bannerTag: latestBanner,
          text: `${atkProfile.name}, "${chosenSkill.aiEffect.moveName}" ile rakibini sertçe mindere çarptı!`,
          isCritical: true,
        });
      }
    }

    // Hasar Hesabı (C++20 dfc_compute_strike_damage ile senkron: yüksek hareket kabiliyeti darbeyi sıyırır!)
    const powerStat =
      rangeState === 'ground'
        ? (atkProfile.stats.wrestling + atkProfile.stats.grappling) / 2
        : atkProfile.stats.striking;
    const rawDmg =
      chosenSkill.aiEffect.baseDamage *
      (0.75 + powerStat / 130) *
      atkBio.strikePowerMult *
      (attackerIsPlayer ? effortEval.damageMult : 1.0) *
      (0.62 + (atkRuntime.stamina / atkRuntime.maxStamina) * 0.45);
    const slipMitigation =
      1.0 - Math.min(0.22, Math.max(0, (defBio.mobilityScore - 50) * 0.003 * defBio.reflexReactionMult));

    const finalDmg = Math.max(3, Math.round(rawDmg * slipMitigation));
    defRuntime.hp = Math.max(0, defRuntime.hp - finalDmg);

    // Bölgesel sağlık & canlı maç yara / morarma / kesik güncellemesi
    if (chosenSkill.aiEffect.legDamageBonus) {
      defRuntime.legHealth = Math.max(10, defRuntime.legHealth - Math.round(finalDmg * 1.15));
      if (defRuntime.legHealth < 62 && !(defRuntime.liveWounds ?? []).includes('UYLUK HASARI')) {
        defRuntime.liveWounds = [...(defRuntime.liveWounds ?? []), 'UYLUK HASARI'];
      }
    } else if (chosenSkill.id === 'box_liver_hook' || chosenSkill.aiEffect.pose === 'clinch_knee') {
      defRuntime.bodyHealth = Math.max(10, defRuntime.bodyHealth - Math.round(finalDmg * 1.1));
      if (chosenSkill.id === 'box_liver_hook') defRuntime.stamina = Math.max(2, defRuntime.stamina - 14);
      if (defRuntime.bodyHealth < 65 && !(defRuntime.liveWounds ?? []).includes('KABURGA MORLUĞU')) {
        defRuntime.liveWounds = [...(defRuntime.liveWounds ?? []), 'KABURGA MORLUĞU'];
      }
    } else if (finalDmg >= 11 && rangeState === 'standup') {
      defRuntime.headHealth = Math.max(10, defRuntime.headHealth - Math.round(finalDmg * 0.95));
      if (finalDmg >= 16) {
        defRuntime.cutLevel = Math.min(1, (defRuntime.cutLevel ?? 0) + 0.35);
        if (!(defRuntime.liveWounds ?? []).includes('KAŞ AÇILDI')) {
          defRuntime.liveWounds = [...(defRuntime.liveWounds ?? []), 'KAŞ AÇILDI'];
        }
      }
    }
    defRuntime.bruiseLevel = Math.min(1, Number(((1 - defRuntime.hp / Math.max(1, defRuntime.maxHp)) * 1.15).toFixed(2)));

    // Pes Ettirme (Submission) Kontrolü
    if (chosenSkill.aiEffect.submissionChance && (rangeState === 'ground' || chosenSkill.id === 'apex_flying_triangle')) {
      rangeState = 'ground';
      const subProb =
        chosenSkill.aiEffect.submissionChance * 0.42 +
        (atkProfile.stats.grappling - defProfile.stats.grappling) * 0.0045 +
        (1 - defRuntime.stamina / defRuntime.maxStamina) * 0.18;

      if (rng() < Math.min(0.62, Math.max(0.06, subProb))) {
        defRuntime.pose = 'knocked_down';
        atkRuntime.pose = 'victory';
        const banner = `PES ETTİ! | SÜRE ${formatClock(nextClock)}`;
        logs.unshift({
          id: `sub-${state.round}-${nextClock}`,
          round: state.round,
          clockSec: nextClock,
          actor: attackerIsPlayer ? 'player' : 'opponent',
          bannerTag: banner,
          text: `KİLİTLEME TAMAMLANDI! ${atkProfile.name}, "${chosenSkill.aiEffect.moveName}" ile ${defProfile.name}'i pes ettirdi (TAP OUT)!`,
          isCritical: true,
        });
        return {
          ...state,
          clockSec: nextClock,
          phase: 'finished',
          rangeState,
          topController,
          player: p,
          opponent: o,
          latestBanner: banner,
          logs,
          winner: attackerIsPlayer ? 'player' : 'opponent',
          finishMethod: 'SUBMISSION',
        };
      }
    }

    // Nakavt / TKO Kontrolü (HP sıfırlandıysa VEYA Flash KO tetiklendiyse!)
    const flashKoProb =
      (chosenSkill.aiEffect.knockdownChance ?? 0) *
      0.26 *
      atkBio.strikePowerMult *
      (2 - defBio.chinDurabilityMult) *
      (defRuntime.hp < defRuntime.maxHp * 0.48 ? 1.55 : 0.45);

    if (defRuntime.hp <= 0 || rng() < flashKoProb) {
      defRuntime.hp = 0;
      defRuntime.pose = 'knocked_down';
      atkRuntime.pose = 'victory';
      const banner = `NAKAVT! | SÜRE ${formatClock(nextClock)}`;
      logs.unshift({
        id: `ko-${state.round}-${nextClock}`,
        round: state.round,
        clockSec: nextClock,
        actor: attackerIsPlayer ? 'player' : 'opponent',
        bannerTag: banner,
        text: `BETON DARBE! ${atkProfile.name}, "${chosenSkill.aiEffect.moveName}" ile ${defProfile.name}'i ${formatClock(nextClock)}'de yere serdi! Hakem araya girdi!`,
        isCritical: true,
      });
      return {
        ...state,
        clockSec: nextClock,
        phase: 'finished',
        rangeState,
        topController,
        player: p,
        opponent: o,
        latestBanner: banner,
        logs,
        winner: attackerIsPlayer ? 'player' : 'opponent',
        finishMethod: 'KO/TKO',
      };
    }

    latestBanner = `${chosenSkill.aiEffect.moveName.toUpperCase()} (-${finalDmg} HP)`;
    logs.unshift({
      id: `hit-${state.round}-${nextClock}`,
      round: state.round,
      clockSec: nextClock,
      actor: attackerIsPlayer ? 'player' : 'opponent',
      bannerTag: finalDmg >= 15 ? `SARSTI! | ${formatClock(nextClock)}` : undefined,
      text: `${atkProfile.name} isabetli "${chosenSkill.aiEffect.moveName}" çıkardı (-${finalDmg} HP).`,
      isCritical: finalDmg >= 15,
    });
  } else {
    // Iskalama / Savunma / Ayağa Kalkma (Stand-up)
    atkRuntime.pose = chosenSkill.aiEffect.pose;
    defRuntime.pose = rangeState === 'ground' ? 'sprawl_defend' : 'high_guard';

    if (rangeState !== 'standup' && rng() < 0.42) {
      rangeState = 'standup';
      topController = null;
      p.isGrounded = false;
      o.isGrounded = false;
      p.xPos = -0.95;
      o.xPos = 0.95;
      logs.unshift({
        id: `esc-${state.round}-${nextClock}`,
        round: state.round,
        clockSec: nextClock,
        actor: attackerIsPlayer ? 'opponent' : 'player',
        text: `${defProfile.name} kafes/minder baskısından sıyrılıp dövüşü tekrar ayağa taşıdı!`,
      });
    } else {
      logs.unshift({
        id: `blk-${state.round}-${nextClock}`,
        round: state.round,
        clockSec: nextClock,
        actor: attackerIsPlayer ? 'opponent' : 'player',
        text: `${defProfile.name}, gelen "${chosenSkill.aiEffect.moveName}" hamlesini sağlam gardla savuşturdu.`,
      });
    }
  }

  // Raund Sonu Kontrolü (5:00 = 300 sn)
  if (nextClock >= 300) {
    const pRoundDmgRatio = p.hp / p.maxHp;
    const oRoundDmgRatio = o.hp / o.maxHp;
    if (pRoundDmgRatio >= oRoundDmgRatio) {
      p.roundsScore.push(10);
      o.roundsScore.push(pRoundDmgRatio - oRoundDmgRatio > 0.25 ? 8 : 9);
    } else {
      o.roundsScore.push(10);
      p.roundsScore.push(oRoundDmgRatio - pRoundDmgRatio > 0.25 ? 8 : 9);
    }

    if (state.round >= state.maxRounds) {
      // Hakem Puan Kararı (Decision)
      const pTotal = p.roundsScore.reduce((a, b) => a + b, 0);
      const oTotal = o.roundsScore.reduce((a, b) => a + b, 0);
      const playerWon = pTotal > oTotal || (pTotal === oTotal && p.hp >= o.hp);
      p.pose = playerWon ? 'victory' : 'idle';
      o.pose = playerWon ? 'idle' : 'victory';
      const banner = `HAKEM KARARI (${pTotal}-${oTotal})`;
      logs.unshift({
        id: `dec-${state.round}`,
        round: state.round,
        clockSec: 300,
        actor: 'referee',
        bannerTag: banner,
        text: `Son zil çaldı! Hakem kartları: ${p.name} (${pTotal}) - ${o.name} (${oTotal}). Kazanan: ${
          playerWon ? p.name : o.name
        }!`,
        isCritical: true,
      });

      return {
        ...state,
        clockSec: 300,
        phase: 'finished',
        player: p,
        opponent: o,
        latestBanner: banner,
        logs,
        winner: playerWon ? 'player' : 'opponent',
        finishMethod: 'DECISION',
      };
    }

    // Raund Arası Köşe Molası!
    p.pose = 'idle';
    o.pose = 'idle';
    logs.unshift({
      id: `brk-${state.round}`,
      round: state.round,
      clockSec: 300,
      actor: 'coach',
      bannerTag: `${state.round}. RAUND BİTTİ — KÖŞE MOLASI`,
      text: `${state.round}. Raund sona erdi! Koç olarak dövüşçüne köşe müdahalesini seç!`,
    });

    return {
      ...state,
      clockSec: 300,
      phase: 'round_break',
      rangeState: 'standup',
      topController: null,
      player: p,
      opponent: o,
      tacticCooldownTicks: 0,
      latestBanner: `KÖŞE MOLASI // ${state.round + 1}. RAUND HAZIRLIĞI`,
      logs,
    };
  }

  return {
    ...state,
    clockSec: nextClock,
    rangeState,
    topController,
    effortMode,
    extraEffortTicksUsed,
    player: p,
    opponent: o,
    recentPlayerCategories: nextRecentCats,
    adaptiveCounterCount: nextAdaptiveCount,
    tacticCooldownTicks: Math.max(0, state.tacticCooldownTicks - 1),
    latestBanner,
    logs: logs.slice(0, 40),
  };
}

export function applyBetweenRoundCornerAction(
  state: FightMatchState,
  action: BetweenRoundActionId
): FightMatchState {
  if (state.phase !== 'round_break') return state;

  const p = { ...state.player, xPos: -0.95, isGrounded: false, pose: 'idle' as const };
  const o = {
    ...state.opponent,
    xPos: 0.95,
    isGrounded: false,
    pose: 'idle' as const,
    hp: Math.min(state.opponent.maxHp, state.opponent.hp + Math.round(state.opponent.maxHp * 0.08)),
    stamina: Math.min(
      state.opponent.maxStamina,
      state.opponent.stamina + Math.round(state.opponent.maxStamina * 0.35)
    ),
  };

  let coachNote = '';
  if (action === 'ice_adrenaline') {
    p.hp = Math.min(p.maxHp, p.hp + Math.round(p.maxHp * 0.18));
    p.legHealth = Math.min(100, p.legHealth + 15);
    p.stamina = Math.min(p.maxStamina, p.stamina + Math.round(p.maxStamina * 0.25));
    coachNote = 'Köşede buz ve adrenalin uygulandı: şişlikler indi, HP toparlandı!';
  } else if (action === 'deep_oxygen') {
    p.hp = Math.min(p.maxHp, p.hp + Math.round(p.maxHp * 0.07));
    p.stamina = Math.min(p.maxStamina, p.stamina + Math.round(p.maxStamina * 0.58));
    coachNote = 'Diyafram oksijen protokolü uygulandı: ciğerler açıldı, Stamina hızla yenilendi!';
  } else {
    p.hp = Math.min(p.maxHp, p.hp + Math.round(p.maxHp * 0.08));
    p.stamina = Math.min(p.maxStamina, p.stamina + Math.round(p.maxStamina * 0.3));
    p.critFocusBonus = Math.min(0.18, p.critFocusBonus + 0.09);
    coachNote = 'Rakibin gard açığı analiz edildi: isabet keskinliği +%9 yükseldi!';
  }

  const nextRound = state.round + 1;
  return {
    ...state,
    round: nextRound,
    clockSec: 0,
    phase: 'fighting',
    rangeState: 'standup',
    topController: null,
    player: p,
    opponent: o,
    latestBanner: `RAUND ${nextRound} BAŞLADI!`,
    logs: [
      {
        id: `corner-${nextRound}`,
        round: nextRound,
        clockSec: 0,
        actor: 'coach',
        bannerTag: `KOÇ MÜDAHALESİ`,
        text: coachNote,
      },
      ...state.logs,
    ],
  };
}
