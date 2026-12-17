// ============================================================================
// DFC KOÇLUK, GELİŞİM AĞI DOĞRULAMA, BESLENME/KAS/DİNLENME VE LİG/DÜŞME MOTORU
// ============================================================================
import { getSkillById } from '../data/martialArts';
import { DIET_PLANS, TRAINING_SESSIONS } from '../data/trainingPlans';
import {
  calculateDynamicWeight,
  calculateProportionalReach,
  calculateProportionalWeight,
} from './anthropometrics';
import type {
  CareerState,
  DietPlanId,
  FighterProfile,
  FighterStats,
  MatchRecord,
  OpponentFighter,
  OrganizationTier,
  TrainingSessionId,
} from '../types/game';

export const SP_MASTERY_XP_REQUIRED = 140;

export function createDefaultFighter(): FighterProfile {
  const heightCm = 180;
  const naturalWeightKg = calculateProportionalWeight(heightCm);
  return {
    id: 'local-fighter-1',
    name: 'Kuzgun',
    nickname: 'Demir Köşe',
    stance: 'orthodox',
    heightCm,
    naturalWeightKg,
    weightKg: naturalWeightKg,
    reachCm: calculateProportionalReach(heightCm),
    musclePct: 38.0,
    bodyFatPct: 14.0,
    restPct: 100,
    cnsFatigue: 5,
    activeDiet: 'balanced_clean',
    skillPoints: 3, // Zorlu başlangıç: 1 ek stil açılır, sonrası için antrenman & yan maç şart!
    skillMasteryXp: 0,
    unlockedSkills: ['box_jab_cross'],
    stats: {
      striking: 35,
      grappling: 31,
      wrestling: 33,
      cardio: 37,
      chin: 37,
      speed: 36,
    },
    cosmetics: {
      skinTone: '#cf9672',
      hairStyle: 'topknot',
      hairColor: '#18181b',
      faceStyle: 'classic_athletic',
      tattooStyle: 'irezumi_torso',
      shortsStyle: 'muay_web',
      shortsPrimaryColor: '#09090b',
      shortsAccentColor: '#ff2a2a',
      gloveColor: '#ff2a2a',
      walkoutHoodie: false,
      outfitStyle: 'shirtless',
      headAccessory: 'nose_bandage',
    },
    injuries: [],
    ageYears: 24,
  };
}

export function createDefaultCareer(): CareerState {
  return {
    currentOrgTier: 1,
    leagueReputation: 0,
    currentRank: 6, // Sıralama dışı
    holdsBelt: false,
    beltsHeldHistory: [],
    consecutiveLosses: 0,
    relegationCount: 0,
    careerDay: 1,
    wins: 0,
    losses: 0,
    koWins: 0,
    subWins: 0,
    defeatedOpponentIds: [],
    matchHistory: [],
    onlineElo: 1000,
    onlineWins: 0,
    onlineLosses: 0,
    campFunds: 1200,
    sessionsSinceLastFight: 0,
    consecutiveRestSessions: 0,
    daysSinceLastFight: 0,
  };
}

/** Kamp içi Azalan Verim (Diminishing Returns): Maç yapmadan peş peşe idman verimi düşürür! */
export function getCampEfficiencyMult(sessionsSinceLastFight: number): number {
  if (sessionsSinceLastFight <= 2) return 1.0;
  if (sessionsSinceLastFight <= 4) return 0.7;
  if (sessionsSinceLastFight <= 6) return 0.45;
  return 0.2;
}

export function isRingRustActive(career: Pick<CareerState, 'consecutiveRestSessions' | 'daysSinceLastFight'>): boolean {
  return (career.consecutiveRestSessions ?? 0) >= 2 || (career.daysSinceLastFight ?? 0) >= 18;
}

export function calculateFighterPower(fighter: FighterProfile): number {
  const s = fighter.stats;
  const avgStat = (s.striking + s.grappling + s.wrestling + s.cardio + s.chin + s.speed) / 6;
  const skillBonus = fighter.unlockedSkills.length * 1.8;
  const conditionFactor = fighter.restPct < 50 ? -6 : 0;
  return Math.round(avgStat + skillBonus + conditionFactor);
}

export interface SkillUnlockCheck {
  allowed: boolean;
  alreadyUnlocked: boolean;
  reasons: string[];
}

const STAT_LABELS_TR: Record<keyof FighterStats, string> = {
  striking: 'Ayakta Vuruş',
  grappling: 'BJJ / Pes Ettirme',
  wrestling: 'Güreş',
  cardio: 'Kardiyo',
  chin: 'Çene Dayanıklılığı',
  speed: 'Hız & Refleks',
};

export function checkSkillUnlock(fighter: FighterProfile, skillId: string): SkillUnlockCheck {
  const node = getSkillById(skillId);
  if (!node) {
    return { allowed: false, alreadyUnlocked: false, reasons: ['Bilinmeyen yetenek düğümü.'] };
  }
  if (fighter.unlockedSkills.includes(skillId)) {
    return { allowed: false, alreadyUnlocked: true, reasons: ['Bu yetenek zaten açıldı.'] };
  }

  const reasons: string[] = [];

  if (fighter.skillPoints < node.costSp) {
    reasons.push(`Yetersiz Yetenek Puanı (${fighter.skillPoints}/${node.costSp} SP). Maç veya idman yap!`);
  }

  for (const preId of node.prereqs) {
    if (!fighter.unlockedSkills.includes(preId)) {
      const preNode = getSkillById(preId);
      reasons.push(`Ön koşul gerekli: "${preNode ? preNode.name : preId}" açılmalı.`);
    }
  }

  if (node.statReq) {
    for (const [k, minVal] of Object.entries(node.statReq) as [keyof FighterStats, number][]) {
      if (fighter.stats[k] < minVal) {
        reasons.push(`${STAT_LABELS_TR[k]} en az ${minVal} olmalı (Şu an: ${fighter.stats[k]}).`);
      }
    }
  }

  if (typeof node.minMusclePct === 'number' && fighter.musclePct < node.minMusclePct) {
    reasons.push(`En az %${node.minMusclePct} Kas Oranı gerekli (Şu an: %${fighter.musclePct.toFixed(1)}).`);
  }

  if (typeof node.maxMusclePct === 'number' && fighter.musclePct > node.maxMusclePct) {
    reasons.push(
      `Bu çevik teknik için Kas Oranı en fazla %${node.maxMusclePct} olmalı (Şu an: %${fighter.musclePct.toFixed(1)} — Diyetle incel!).`
    );
  }

  return {
    allowed: reasons.length === 0,
    alreadyUnlocked: false,
    reasons,
  };
}

export function unlockSkillNode(fighter: FighterProfile, skillId: string): FighterProfile {
  const check = checkSkillUnlock(fighter, skillId);
  const node = getSkillById(skillId);
  if (!check.allowed || !node) return fighter;

  const nextStats = { ...fighter.stats };
  if (node.art === 'boxing' || node.art === 'muay_thai' || node.art === 'kickboxing') {
    nextStats.striking = Math.min(100, nextStats.striking + 1);
  } else if (node.art === 'bjj') {
    nextStats.grappling = Math.min(100, nextStats.grappling + 1);
  } else if (node.art === 'wrestling' || node.art === 'sambo') {
    nextStats.wrestling = Math.min(100, nextStats.wrestling + 1);
  } else if (node.art === 'hybrid') {
    nextStats.striking = Math.min(100, nextStats.striking + 2);
    nextStats.grappling = Math.min(100, nextStats.grappling + 2);
  }

  return {
    ...fighter,
    skillPoints: fighter.skillPoints - node.costSp,
    unlockedSkills: [...fighter.unlockedSkills, skillId],
    stats: nextStats,
  };
}

export function changeDietPlan(fighter: FighterProfile, dietId: DietPlanId): FighterProfile {
  return {
    ...fighter,
    activeDiet: dietId,
  };
}

export interface TrainingOutcome {
  fighter: FighterProfile;
  career: CareerState;
  earnedSp: number;
  overtrainedInjury: boolean;
  summaryTr: string;
}

export function executeTrainingSession(
  fighter: FighterProfile,
  career: CareerState,
  sessionId: TrainingSessionId
): TrainingOutcome {
  const session = TRAINING_SESSIONS.find((s) => s.id === sessionId);
  const diet = DIET_PLANS.find((d) => d.id === fighter.activeDiet) ?? DIET_PLANS[0];
  if (!session) {
    return {
      fighter,
      career,
      earnedSp: 0,
      overtrainedInjury: false,
      summaryTr: 'Geçersiz antrenman programı.',
    };
  }

  const currentFunds = career.campFunds ?? 1200;
  if (currentFunds < session.costFunds) {
    return {
      fighter,
      career,
      earnedSp: 0,
      overtrainedInjury: false,
      summaryTr: `Yetersiz kamp bütçesi ($${currentFunds} / $${session.costFunds})! Ücretsiz dinlenme yap veya maça çıkıp ödül kazan.`,
    };
  }

  const isRestSession = session.category === 'rest';
  const sessionsSince = career.sessionsSinceLastFight ?? 0;
  const campEff = isRestSession ? 1.0 : getCampEfficiencyMult(sessionsSince);
  const prevInjuries = fighter.injuries ?? [];
  const hasSevereInjury = prevInjuries.some((i) => i.severity === 'severe');

  // Dinlenme düşükken veya ağır yaralıyken idman sürantrene / nüks riski doğurur
  const overtrainedInjury = !isRestSession && (fighter.restPct < 28 || fighter.cnsFatigue > 78 || (hasSevereInjury && session.category === 'muscle'));

  const nextMuscle = Number(
    Math.min(
      58,
      Math.max(24, fighter.musclePct + (session.muscleDelta + (isRestSession ? 0 : diet.muscleDeltaMod * 0.4)) * campEff)
    ).toFixed(1)
  );

  const nextFat = Number(
    Math.min(
      32,
      Math.max(6, fighter.bodyFatPct + (session.fatDelta + diet.fatDeltaPerSession) * (isRestSession ? 1 : Math.max(0.5, campEff)))
    ).toFixed(1)
  );

  const nextWeight = calculateDynamicWeight(fighter.naturalWeightKg, nextMuscle, nextFat);

  const nextRest = Math.min(
    100,
    Math.max(
      0,
      Math.round(fighter.restPct + session.restDelta + (isRestSession ? diet.restRecoveryBonus : 0))
    )
  );

  const nextCns = Math.min(
    100,
    Math.max(0, Math.round(fighter.cnsFatigue + session.cnsFatigueDelta))
  );

  const nextStats: FighterStats = { ...fighter.stats };
  if (!overtrainedInjury) {
    for (const [statKey, delta] of Object.entries(session.statGains) as [keyof FighterStats, number][]) {
      const restFactor = fighter.restPct < 50 ? 0.5 : 1.0;
      const effectiveDelta = campEff >= 0.4 ? Math.max(1, Math.round(delta * restFactor * campEff)) : 0;
      nextStats[statKey] = Math.min(100, nextStats[statKey] + effectiveDelta);
    }
  } else {
    nextStats.speed = Math.max(20, nextStats.speed - 1);
    nextStats.chin = Math.max(20, nextStats.chin - 1);
  }

  // Aktif yaraların iyileşme gün sayacını ilerlet (ağır idman yarayı iyileştirmez, nüksettirebilir!)
  const healDays = isRestSession ? session.daysCost + session.injuryHealDays : 0;
  let updatedInjuries = prevInjuries
    .map((inj) => ({
      ...inj,
      daysRemaining: inj.daysRemaining - healDays + (overtrainedInjury ? 2 : 0),
    }))
    .filter((inj) => inj.daysRemaining > 0);

  if (overtrainedInjury && updatedInjuries.length === 0) {
    updatedInjuries = [
      {
        id: `inj-ot-${Date.now()}`,
        zone: 'shoulder',
        nameTr: 'Sürantrene Omuz Zorlanması',
        severity: 'minor',
        daysRemaining: 4,
        totalDays: 4,
        statPenaltySummary: 'Vuruş/Güreş Gücü -%8',
      },
    ];
  }

  // Azalan Verim + Enerji durumuna göre SP Uzmanlık XP kazanımı
  const rawXp = overtrainedInjury ? 8 : Math.round(session.masteryXpGain * campEff);
  const totalXp = fighter.skillMasteryXp + rawXp;
  const earnedSp = Math.floor(totalXp / SP_MASTERY_XP_REQUIRED);
  const remainingXp = totalXp % SP_MASTERY_XP_REQUIRED;

  const nextSessionsSince = isRestSession ? sessionsSince : sessionsSince + 1;
  const nextConsecutiveRest = sessionId === 'medical_clinic'
    ? career.consecutiveRestSessions ?? 0
    : isRestSession
      ? (career.consecutiveRestSessions ?? 0) + 1
      : 0;
  const nextDaysSince = (career.daysSinceLastFight ?? 0) + session.daysCost;

  const updatedFighter: FighterProfile = {
    ...fighter,
    musclePct: nextMuscle,
    bodyFatPct: nextFat,
    weightKg: nextWeight,
    restPct: nextRest,
    cnsFatigue: nextCns,
    skillPoints: fighter.skillPoints + earnedSp,
    skillMasteryXp: remainingXp,
    stats: nextStats,
    injuries: updatedInjuries,
  };

  const ringRustWarn = nextConsecutiveRest >= 2 || nextDaysSince >= 18;
  const updatedCareer: CareerState = {
    ...career,
    careerDay: career.careerDay + session.daysCost,
    campFunds: currentFunds - session.costFunds,
    sessionsSinceLastFight: nextSessionsSince,
    consecutiveRestSessions: nextConsecutiveRest,
    daysSinceLastFight: nextDaysSince,
    lastAlertBanner: overtrainedInjury
      ? {
          type: 'injury',
          title: 'SÜRANTRENE & YARA NÜKSÜ!',
          detail:
            'Dövüşçüyü dinlendirmeden veya yaralıyken ağır idmana soktun! Hemen Fizyoterapi / Spor Kliniği uygula!',
        }
      : ringRustWarn
        ? {
            type: 'injury',
            title: 'PASLANMA (RING RUST) RİSKİ!',
            detail:
              'Art arda çok fazla dinlenme veya maçsız gün birikti! 1. Raundda tepki hızın düşecek — teknik sparring yap veya maça çık.',
          }
        : career.lastAlertBanner,
  };

  return {
    fighter: updatedFighter,
    career: updatedCareer,
    earnedSp,
    overtrainedInjury,
    summaryTr: overtrainedInjury
      ? 'Sürantrene uyarısı! Yorgun veya yaralı vücut zorlandı, yara iyileşmesi uzadı.'
      : `${session.nameTr} (${session.daysCost} gün${session.costFunds > 0 ? `, -$${session.costFunds}` : ''}) · Verim %${Math.round(campEff * 100)} · Kilo: ${nextWeight} kg.${
          earnedSp > 0 ? ` +${earnedSp} SP!` : ''
        }`,
  };
}

export interface MatchAccessStatus {
  canFightNormal: boolean;
  canForceRiskyCallout: boolean;
  isLocked: boolean;
  lockReason?: string;
  riskWarning?: string;
}

/**
 * Yan Dövüşler, 5 Ana Sıralama Dövüşçüsü ve Şampiyon için giriş & risk kuralları:
 * - Gelişmeden ana dövüşçülerle direkt güvenli dövüşülemez!
 * - %40 itibara ulaşıldığında "Erken Riskli Meydan Okuma" açılır; ancak hazırlıksız girip
 *   kaybedilirse Sıralama, Kemer ve Lig Düşmesi (Relegation) cezası tetiklenir!
 */
export function evaluateMatchAccess(
  fighter: FighterProfile,
  career: CareerState,
  opponent: OpponentFighter
): MatchAccessStatus {
  if (opponent.orgTier !== career.currentOrgTier) {
    return {
      canFightNormal: false,
      canForceRiskyCallout: false,
      isLocked: true,
      lockReason: 'Bu rakip mevcut organizasyon liginde değil.',
    };
  }

  if (opponent.kind === 'side') {
    if (career.leagueReputation < opponent.requiredReputation) {
      return {
        canFightNormal: false,
        canForceRiskyCallout: false,
        isLocked: true,
        lockReason: `Bu yan dövüş için ${opponent.requiredReputation} Lig İtibarı gerekiyor.`,
      };
    }
    return { canFightNormal: true, canForceRiskyCallout: false, isLocked: false };
  }

  // Şampiyonluk maçı: En az Sıralama #2 veya #1 olunmalı ya da yeterli itibar toplanmalı
  const rep = career.leagueReputation;
  const reqRep = opponent.requiredReputation;
  const fighterPower = calculateFighterPower(fighter);
  const oppPower = Math.round(
    (opponent.stats.striking +
      opponent.stats.grappling +
      opponent.stats.wrestling +
      opponent.stats.cardio +
      opponent.stats.chin +
      opponent.stats.speed) /
      6 +
      opponent.unlockedSkills.length * 1.8
  );

  if (rep >= reqRep && (opponent.kind !== 'champion' || career.currentRank <= 2)) {
    // Normal hak edilmiş maç, yine de güç farkı çoksa uyar
    return {
      canFightNormal: true,
      canForceRiskyCallout: false,
      isLocked: false,
      riskWarning:
        fighterPower + 8 < oppPower
          ? 'İtibarın yeterli ancak fiziksel gücün rakibin altında; kaybedersen kemer/lig tehlikeye girebilir!'
          : undefined,
    };
  }

  // En az %40 itibar toplandıysa oyuncu "Gelişmeden Erken Meydan Okuma" kumarı oynayabilir!
  const minCalloutRep = Math.floor(reqRep * 0.40);
  if (rep >= minCalloutRep) {
    return {
      canFightNormal: false,
      canForceRiskyCallout: true,
      isLocked: false,
      riskWarning: `GELİŞMEDEN ERKEN MEYDAN OKUMA RİSKİ! (${rep}/${reqRep} İtibar). Bu maça hazır olmadan çıkıp yenilirsen SIRALAMAN, KEMERİN ve BULUNDUĞUN LİG DÜŞEBİLİR!`,
    };
  }

  return {
    canFightNormal: false,
    canForceRiskyCallout: false,
    isLocked: true,
    lockReason: `Ana sıralama dövüşçüsüyle karşılaşmak için önce Yan Dövüşlerde gelişmelisin! (Gereken min. İtibar: ${minCalloutRep}, Şu an: ${rep})`,
  };
}

export function generatePostMatchInjuries(
  damage?: import('../types/game').MatchDamageSummary
): import('../types/game').FighterInjury[] {
  if (!damage) return [];
  const list: import('../types/game').FighterInjury[] = [];
  const ts = Date.now();
  if (damage.headHealth < 58 || damage.wasKnockedDown) {
    const severe = damage.headHealth < 35 || damage.wasKnockedDown;
    list.push({
      id: `inj-head-${ts}`,
      zone: 'head',
      nameTr: severe ? 'Ağır Kaş Açılması & Çene Şişliği' : 'Göz Altı Morluğu',
      severity: severe ? 'severe' : 'moderate',
      daysRemaining: severe ? 9 : 5,
      totalDays: severe ? 9 : 5,
      statPenaltySummary: severe ? 'Çene Dayanıklılığı -%14' : 'Çene Dayanıklılığı -%9',
    });
  }
  if (damage.bodyHealth < 62 || damage.extraEffortTicksUsed >= 8) {
    list.push({
      id: `inj-body-${ts + 1}`,
      zone: 'body',
      nameTr: 'Kaburga Ezilmesi & Diyafram Baskısı',
      severity: damage.bodyHealth < 40 ? 'severe' : 'moderate',
      daysRemaining: damage.bodyHealth < 40 ? 8 : 4,
      totalDays: damage.bodyHealth < 40 ? 8 : 4,
      statPenaltySummary: 'Maç Oksijen Tüketimi +%18',
    });
  }
  if (damage.legHealth < 62) {
    list.push({
      id: `inj-leg-${ts + 2}`,
      zone: 'legs',
      nameTr: 'Uyluk & Diz Kirişi Hassasiyeti',
      severity: damage.legHealth < 38 ? 'severe' : 'moderate',
      daysRemaining: damage.legHealth < 38 ? 8 : 4,
      totalDays: damage.legHealth < 38 ? 8 : 4,
      statPenaltySummary: 'Hareket Kabiliyeti -12',
    });
  }
  if (damage.wasSubmitted) {
    list.push({
      id: `inj-sh-${ts + 3}`,
      zone: 'shoulder',
      nameTr: 'Eklem & Omuz Bağ Zorlanması',
      severity: 'moderate',
      daysRemaining: 6,
      totalDays: 6,
      statPenaltySummary: 'Vuruş/Güreş Gücü -%8',
    });
  }
  return list.slice(0, 3);
}

export function settleStoryMatch(
  fighter: FighterProfile,
  career: CareerState,
  opponent: OpponentFighter,
  result: 'WIN' | 'LOSS',
  method: 'KO/TKO' | 'SUBMISSION' | 'DECISION',
  round: number,
  clockSec: number,
  wasRiskyCallout: boolean,
  damageSummary?: import('../types/game').MatchDamageSummary
): { fighter: FighterProfile; career: CareerState } {
  const mins = Math.floor(clockSec / 60);
  const secs = String(clockSec % 60).padStart(2, '0');
  const timeFormatted = `${mins}:${secs}`;
  const matchPurseBase = opponent.kind === 'champion' ? 2200 : opponent.kind === 'ranked' ? 1150 : 620;
  const fightPurse = (result === 'WIN' ? matchPurseBase : Math.round(matchPurseBase * 0.45)) * career.currentOrgTier;
  const newInjuries = generatePostMatchInjuries(damageSummary);
  const existingHealing = (fighter.injuries ?? [])
    .map((i) => ({ ...i, daysRemaining: i.daysRemaining - 4 }))
    .filter((i) => i.daysRemaining > 0);
  const mergedInjuries = [...existingHealing, ...newInjuries].slice(0, 3);

  let nextTier: OrganizationTier = career.currentOrgTier;
  let nextRep = career.leagueReputation;
  let nextRank = career.currentRank;
  let nextBelt = career.holdsBelt;
  let beltChange: MatchRecord['beltChange'] = 'NONE';
  let relegated = false;
  let nextConsecutiveLosses = career.consecutiveLosses;
  let nextRelegationCount = career.relegationCount;
  let alertBanner: CareerState['lastAlertBanner'] = undefined;

  const earnedSp =
    result === 'WIN'
      ? opponent.rewardSp + (method !== 'DECISION' ? 1 : 0)
      : 1; // Mağlubiyette de tecrübeden 1 SP kazanılır

  if (result === 'WIN') {
    nextConsecutiveLosses = 0;
    nextRep += opponent.rewardRep;

    if (opponent.kind === 'ranked' && typeof opponent.rank === 'number') {
      nextRank = Math.min(nextRank, opponent.rank);
    }

    if (opponent.kind === 'champion') {
      nextRank = 0;
      nextBelt = true;
      beltChange = 'WON_BELT';

      const beltsHistory = career.beltsHeldHistory.includes(career.currentOrgTier)
        ? career.beltsHeldHistory
        : [...career.beltsHeldHistory, career.currentOrgTier];

      if (career.currentOrgTier < 3) {
        nextTier = (career.currentOrgTier + 1) as OrganizationTier;
        nextRep = 0;
        nextRank = 6;
        nextBelt = true; // Alt lig şampiyonu ünvanıyla üst lige terfi!
        alertBanner = {
          type: 'promotion',
          title: `${career.currentOrgTier}. LİG ŞAMPİYONLUĞU & ÜST ORGANİZASYONA TERFİ!`,
          detail: `${opponent.name} mağlup edildi! Kemeri beline taktın ve ${nextTier}. Organizasyon kontratını imzaladın!`,
        };
      } else {
        alertBanner = {
          type: 'belt_won',
          title: 'MUTLAK DFC DÜNYA ŞAMPİYONU!',
          detail: `${opponent.name} devrildi! Tüm organizasyonların zirvesine çıktın. Şimdi kemerini koru veya Online Arenaya hükmet!`,
        };
      }

      const record: MatchRecord = {
        id: `m-${Date.now()}`,
        day: career.careerDay,
        mode: 'story_title',
        orgTier: career.currentOrgTier,
        opponentName: opponent.name,
        result,
        method,
        round,
        timeFormatted,
        earnedSp,
        reputationDelta: opponent.rewardRep,
        relegated: false,
        beltChange,
      };

      return {
        fighter: {
          ...fighter,
          skillPoints: fighter.skillPoints + earnedSp,
          restPct: Math.max(15, fighter.restPct - 35),
          cnsFatigue: Math.min(100, fighter.cnsFatigue + 20),
          injuries: mergedInjuries,
        },
        career: {
          ...career,
          currentOrgTier: nextTier,
          leagueReputation: nextRep,
          currentRank: nextRank,
          holdsBelt: nextBelt,
          beltsHeldHistory: beltsHistory,
          consecutiveLosses: 0,
          careerDay: career.careerDay + 5,
          campFunds: (career.campFunds ?? 1200) + fightPurse,
          sessionsSinceLastFight: 0,
          consecutiveRestSessions: 0,
          daysSinceLastFight: 0,
          wins: career.wins + 1,
          koWins: career.koWins + (method === 'KO/TKO' ? 1 : 0),
          subWins: career.subWins + (method === 'SUBMISSION' ? 1 : 0),
          defeatedOpponentIds: Array.from(new Set([...career.defeatedOpponentIds, opponent.id])),
          matchHistory: [record, ...career.matchHistory].slice(0, 30),
          lastAlertBanner: alertBanner,
        },
      };
    }
  } else {
    // MAĞLUBİYET: Kemer Kaybı, Sıralama Gerilemesi ve Gelişmeden Dövüşüldüyse LİG DÜŞMESİ (Relegation)!
    nextConsecutiveLosses += 1;
    const repPenalty = wasRiskyCallout ? 115 : 55;
    nextRep = Math.max(0, nextRep - repPenalty);

    if (nextBelt) {
      nextBelt = false;
      beltChange = 'LOST_BELT';
      nextRank = 2;
      alertBanner = {
        type: 'belt_lost',
        title: 'KEMER KAYBEDİLDİ!',
        detail: `${opponent.name} karşısında alınan yenilgiyle şampiyonluk kemerini kaybettin!`,
      };
    } else if (nextRank < 6) {
      nextRank = Math.min(6, nextRank + (wasRiskyCallout ? 2 : 1));
    }

    // LİG DÜŞMESİ (RELEGATION) ŞARTI:
    // Üst liglerde (2. veya 3. Lig) gelişmeden erken meydan okuyup yenilmek VEYA üst üste 2 kez kaybetmek alt lige düşürür!
    if (career.currentOrgTier > 1 && (wasRiskyCallout || nextConsecutiveLosses >= 2)) {
      relegated = true;
      nextTier = (career.currentOrgTier - 1) as OrganizationTier;
      nextRelegationCount += 1;
      nextConsecutiveLosses = 0;
      nextRank = 3;
      nextRep = 140;
      if (nextBelt) {
        nextBelt = false;
        beltChange = 'LOST_BELT';
      }
      alertBanner = {
        type: 'relegation',
        title: 'LİG VE SIRALAMA DÜŞMESİ (RELEGATION)!',
        detail: wasRiskyCallout
          ? `Yeterince gelişmeden ${opponent.name} maçına çıktın ve ağır mağlup oldun! Organizasyon kontratını feshetti — ${nextTier}. Lige düştün!`
          : `Üst üste alınan mağlubiyetler sonucu ${career.currentOrgTier}. Ligden ${nextTier}. Lige düşürüldün! Kamp yapıp yeniden yüksel!`,
      };
    }
  }

  const record: MatchRecord = {
    id: `m-${Date.now()}`,
    day: career.careerDay,
    mode:
      opponent.kind === 'champion'
        ? 'story_title'
        : opponent.kind === 'ranked'
          ? 'story_ranked'
          : 'story_side',
    orgTier: career.currentOrgTier,
    opponentName: opponent.name,
    result,
    method,
    round,
    timeFormatted,
    earnedSp,
    reputationDelta: result === 'WIN' ? opponent.rewardRep : -(wasRiskyCallout ? 115 : 55),
    relegated,
    beltChange,
  };

  return {
    fighter: {
      ...fighter,
      skillPoints: fighter.skillPoints + earnedSp,
      restPct: Math.max(10, fighter.restPct - (result === 'LOSS' ? 45 : 32)),
      cnsFatigue: Math.min(100, fighter.cnsFatigue + (result === 'LOSS' ? 28 : 18)),
      injuries: mergedInjuries,
    },
    career: {
      ...career,
      currentOrgTier: nextTier,
      leagueReputation: nextRep,
      currentRank: nextRank,
      holdsBelt: nextBelt,
      consecutiveLosses: nextConsecutiveLosses,
      relegationCount: nextRelegationCount,
      careerDay: career.careerDay + 4,
      campFunds: (career.campFunds ?? 1200) + fightPurse,
      sessionsSinceLastFight: 0,
      consecutiveRestSessions: 0,
      daysSinceLastFight: 0,
      wins: career.wins + (result === 'WIN' ? 1 : 0),
      losses: career.losses + (result === 'LOSS' ? 1 : 0),
      koWins: career.koWins + (result === 'WIN' && method === 'KO/TKO' ? 1 : 0),
      subWins: career.subWins + (result === 'WIN' && method === 'SUBMISSION' ? 1 : 0),
      defeatedOpponentIds:
        result === 'WIN'
          ? Array.from(new Set([...career.defeatedOpponentIds, opponent.id]))
          : career.defeatedOpponentIds,
      matchHistory: [record, ...career.matchHistory].slice(0, 30),
      lastAlertBanner: alertBanner,
    },
  };
}
