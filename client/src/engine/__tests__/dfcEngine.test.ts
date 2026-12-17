import { describe, expect, it } from 'vitest';
import { getOpponentsByOrg, OPPONENTS } from '../../data/organizations';
import {
  calculateDynamicWeight,
  calculateProportionalReach,
  calculateProportionalWeight,
  computeGrappleExertionMultiplier,
  evaluateBiomechanics,
} from '../anthropometrics';
import {
  checkSkillUnlock,
  createDefaultCareer,
  createDefaultFighter,
  evaluateMatchAccess,
  executeTrainingSession,
  generatePostMatchInjuries,
  getCampEfficiencyMult,
  isRingRustActive,
  settleStoryMatch,
  SP_MASTERY_XP_REQUIRED,
  unlockSkillNode,
} from '../coachSystem';
import {
  applyBetweenRoundCornerAction,
  createInitialFightState,
  evaluateExtraEffortForMatch,
  opponentToProfile,
  setFightEffortMode,
  stepFightTick,
} from '../fightSimulator';
import {
  computeMorphWeights,
  PAIRED_POSE_MAP,
  resolveSoloMoveSpec,
} from '../../components/three/fightDirector';

describe('DFC Anthropometrics & Biomechanics (Boy-Kilo Orantısı & Kas/Diyet/Dinlenme)', () => {
  it('calculates proportional natural weight and reach from user-selected height', () => {
    const w165 = calculateProportionalWeight(165);
    const w185 = calculateProportionalWeight(185);
    const w202 = calculateProportionalWeight(202);

    expect(w165).toBeGreaterThan(60);
    expect(w185).toBeGreaterThan(w165);
    expect(w202).toBeGreaterThan(w185);
    expect(calculateProportionalReach(180)).toBe(185);
  });

  it('applies Muscle Oxygen Tax, severe weight-cut chin penalty, and low-rest reflex drop', () => {
    const base = createDefaultFighter();
    const heavyMuscle = {
      ...base,
      musclePct: 51,
      weightKg: calculateDynamicWeight(base.naturalWeightKg, 51, 14),
    };
    const extremeCut = {
      ...base,
      bodyFatPct: 6.5,
      weightKg: base.naturalWeightKg - 9.5,
    };
    const exhausted = {
      ...base,
      restPct: 25,
      cnsFatigue: 75,
    };

    const bioBase = evaluateBiomechanics(base);
    const bioMuscle = evaluateBiomechanics(heavyMuscle);
    const bioCut = evaluateBiomechanics(extremeCut);
    const bioExhausted = evaluateBiomechanics(exhausted);

    expect(bioMuscle.strikePowerMult).toBeGreaterThan(bioBase.strikePowerMult);
    expect(bioMuscle.o2DrainMult).toBeGreaterThan(bioBase.o2DrainMult);
    expect(bioMuscle.mobilityScore).toBeLessThan(bioBase.mobilityScore);
    expect(bioMuscle.animSpeedMult).toBeLessThan(bioBase.animSpeedMult);
    expect(bioCut.chinDurabilityMult).toBeLessThan(bioBase.chinDurabilityMult);
    expect(bioExhausted.reflexReactionMult).toBeLessThan(bioBase.reflexReactionMult);
    expect(bioExhausted.injuryRiskPct).toBeGreaterThan(bioBase.injuryRiskPct);
  });

  it('reduces fighter weight and boosts mobility when doing cardio sessions', () => {
    const start = createDefaultFighter();
    const career = createDefaultCareer();
    const afterCardio = executeTrainingSession(start, career, 'vo2_cardio').fighter;
    const bioBefore = evaluateBiomechanics(start);
    const bioAfter = evaluateBiomechanics(afterCardio);

    expect(afterCardio.weightKg).toBeLessThan(start.weightKg);
    expect(afterCardio.bodyFatPct).toBeLessThan(start.bodyFatPct);
    expect(bioAfter.mobilityScore).toBeGreaterThanOrEqual(bioBefore.mobilityScore);
  });
});

describe('DFC Multi-Style Skill Web (Zorlu Gelişim Ağı & Melez Sinerjiler)', () => {
  it('blocks high-tier and hybrid skills when prerequisites or physical stats are missing', () => {
    const f = createDefaultFighter();
    const checkTier3 = checkSkillUnlock(f, 'box_liver_hook');
    expect(checkTier3.allowed).toBe(false);
    expect(checkTier3.reasons.length).toBeGreaterThan(0);

    const checkApex = checkSkillUnlock(f, 'apex_flying_triangle');
    expect(checkApex.allowed).toBe(false);
  });

  it('allows unlocking multi-style Tier 1 skills and enforces tighter v5.0 SP economy', () => {
    let f = createDefaultFighter(); // v5.0 starts with tighter 3 SP & box_jab_cross
    expect(f.skillPoints).toBe(3);
    expect(checkSkillUnlock(f, 'mt_calf_kick').allowed).toBe(true);
    f = unlockSkillNode(f, 'mt_calf_kick'); // -2 SP -> 1 SP left
    expect(f.unlockedSkills).toContain('mt_calf_kick');
    expect(f.skillPoints).toBe(1);

    // Not enough SP left for a 3rd style without training or fighting!
    expect(checkSkillUnlock(f, 'kb_blitz_step').allowed).toBe(false);
  });
});

describe('DFC Coach Camp, 3 Organizations (42 Opponents), Side Fights & Relegation', () => {
  it('contains 42 diverse opponents across 3 organizations covering all 8 archetypes', () => {
    expect(OPPONENTS.length).toBe(42);
    expect(getOpponentsByOrg(1).length).toBe(14);
    expect(getOpponentsByOrg(2).length).toBe(14);
    expect(getOpponentsByOrg(3).length).toBe(14);
    const archetypes = new Set(OPPONENTS.map((o) => o.archetype));
    expect(archetypes.size).toBe(8);
    expect(archetypes.has('sambo_specialist')).toBe(true);
    expect(archetypes.has('kickboxing_prodigy')).toBe(true);
  });

  it('requires harder 140 Mastery XP per SP during training and recovers on rest sessions', () => {
    expect(SP_MASTERY_XP_REQUIRED).toBe(140);
    let f = createDefaultFighter();
    let c = createDefaultCareer();

    // 4 pad_striking sessions (4 x 36 = 144 XP >= 140 XP) grants +1 SP!
    for (let i = 0; i < 4; i++) {
      const res = executeTrainingSession(f, c, 'pad_striking');
      f = res.fighter;
      c = res.career;
    }
    expect(f.skillPoints).toBeGreaterThan(3);
    expect(f.restPct).toBeLessThan(100);

    const restRes = executeTrainingSession(f, c, 'ice_bath_sleep');
    expect(restRes.fighter.restPct).toBeGreaterThan(f.restPct);
    expect(restRes.fighter.cnsFatigue).toBeLessThan(f.cnsFatigue);
  });

  it('prevents direct access to high ranked main contenders without reputation and triggers Relegation on early risky loss', () => {
    const f = createDefaultFighter();
    const cTier2 = {
      ...createDefaultCareer(),
      currentOrgTier: 2 as const,
      holdsBelt: true,
      leagueReputation: 0,
    };

    const org2Opps = getOpponentsByOrg(2);
    const side1 = org2Opps.find((o) => o.kind === 'side')!;
    const rank1 = org2Opps.find((o) => o.rank === 1)!;
    const rank5 = org2Opps.find((o) => o.rank === 5)!;

    // Side fight is open immediately for grinding
    expect(evaluateMatchAccess(f, cTier2, side1).canFightNormal).toBe(true);
    // Main contender #1 is locked at 0 reputation
    expect(evaluateMatchAccess(f, cTier2, rank1).isLocked).toBe(true);

    // At partial reputation (45 / 110), #5 allows Early Risky Callout with warning
    const partialCareer = { ...cTier2, leagueReputation: 45 };
    const riskyAccess = evaluateMatchAccess(f, partialCareer, rank5);
    expect(riskyAccess.canForceRiskyCallout).toBe(true);

    // Losing an underdeveloped risky callout drops belt AND relegates from Org 2 -> Org 1!
    const afterLoss = settleStoryMatch(
      f,
      partialCareer,
      rank5,
      'LOSS',
      'KO/TKO',
      1,
      58,
      true
    );
    expect(afterLoss.career.currentOrgTier).toBe(1);
    expect(afterLoss.career.holdsBelt).toBe(false);
    expect(afterLoss.career.relegationCount).toBe(1);
    expect(afterLoss.career.lastAlertBanner?.type).toBe('relegation');
  });
});

describe('DFC Autonomous AI Fight Simulator', () => {
  it('simulates full autonomous multi-round MMA fights cleanly through round breaks to a valid finish', () => {
    const player = createDefaultFighter();
    const opp = opponentToProfile(getOpponentsByOrg(1)[0]);

    // Deterministic pseudo-RNG
    let seed = 42;
    const rng = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };

    let state = createInitialFightState(player, opp, false);
    let safety = 0;
    while (state.phase !== 'finished' && safety < 200) {
      if (state.phase === 'round_break') {
        state = applyBetweenRoundCornerAction(state, 'deep_oxygen');
      } else {
        state = stepFightTick(state, player, opp, rng);
      }
      safety++;
    }

    expect(state.phase).toBe('finished');
    expect(['player', 'opponent']).toContain(state.winner);
    expect(['KO/TKO', 'SUBMISSION', 'DECISION']).toContain(state.finishMethod);
  });

  it('computes continuous GPU morph target weights (Muscle/Fat/Lean) and resolves paired grappling specs', () => {
    const bulky = computeMorphWeights(52, 13);
    const heavyFat = computeMorphWeights(34, 27);
    const shredded = computeMorphWeights(36, 7.5);

    expect(bulky.Muscle).toBeGreaterThan(0.8);
    expect(heavyFat.Fat).toBeGreaterThan(0.8);
    expect(shredded.Lean).toBeGreaterThan(0.7);
    expect(shredded.Fat).toBe(0);

    // Paired grappling & wrestling director verification
    expect(PAIRED_POSE_MAP.double_leg?.atkClip).toBe('DoubleLeg_Atk');
    expect(PAIRED_POSE_MAP.double_leg?.defClip).toBe('DoubleLeg_Def');
    expect(PAIRED_POSE_MAP.clinch_knee?.pairDist).toBeGreaterThan(0.5);
    expect(PAIRED_POSE_MAP.ground_pound?.atkClip).toBe('GroundPound_Atk');
    expect(PAIRED_POSE_MAP.submission_lock?.atkClip).toBe('Armbar_Atk');
    expect(resolveSoloMoveSpec('jab', 1).clip).toBe('Combo_JabCrossHook');
    expect(resolveSoloMoveSpec('cross', 2).clip).toBe('SupermanPunch');
    expect(resolveSoloMoveSpec('low_kick', 1).clip).toBe('Combo_OneTwoLowKick');
    expect(resolveSoloMoveSpec('high_kick', 1).clip).toBe('QuestionMarkKick');
    expect(resolveSoloMoveSpec('high_kick', 2).clip).toBe('Combo_CrossBodyKick');
    expect(resolveSoloMoveSpec('spinning_kick', 2).clip).toBe('SpinningBackFist');
  });

  it('triggers Adaptive Opponent AI counter in Tier 3 when player spams repetitive striking', () => {
    const player = {
      ...createDefaultFighter(),
      stats: { striking: 95, grappling: 60, wrestling: 60, cardio: 95, chin: 90, speed: 99 },
      unlockedSkills: ['box_jab_cross'],
    };
    const opp = opponentToProfile(getOpponentsByOrg(3)[0]);
    let state = createInitialFightState(player, opp, false, 3);
    state.recentPlayerCategories = ['striking', 'striking'];

    // Deterministic RNG returning 0.1 ensures player initiative & adaptive counter firing
    const next = stepFightTick(state, player, opp, () => 0.1);
    expect(next.adaptiveCounterCount).toBeGreaterThan(0);
    expect(next.latestBanner).toContain('ADAPTİF KONTRA');
  });

  it('enforces grappling exertion for unrested/bulky/obese fighters, opponent-scaled Extra Effort, camp diminishing returns, Ring Rust & clinic healing', () => {
    const fit = createDefaultFighter();
    const restedMult = computeGrappleExertionMultiplier(fit);
    const unrestedObese = {
      ...fit,
      restPct: 30,
      cnsFatigue: 75,
      musclePct: 51,
      bodyFatPct: 26,
      weightKg: 108,
    };
    const heavyMult = computeGrappleExertionMultiplier(unrestedObese);
    expect(restedMult).toBeLessThan(1.05);
    expect(heavyMult).toBeGreaterThan(2.0);

    // Extra effort vs far stronger Tier 3 champion yields much smaller bonus than against peer
    const tier3Champ = opponentToProfile(getOpponentsByOrg(3)[getOpponentsByOrg(3).length - 1]);
    const effVsChamp = evaluateExtraEffortForMatch(fit, tier3Champ, 0.9, true, 'extra_effort');
    const effVsPeer = evaluateExtraEffortForMatch(fit, fit, 0.9, false, 'extra_effort');
    expect(effVsChamp.damageMult).toBeLessThan(effVsPeer.damageMult);
    expect(effVsChamp.staminaBurnMult).toBeGreaterThan(2.0);

    let fState = createInitialFightState(fit, tier3Champ, true, 3);
    fState = setFightEffortMode(fState, 'extra_effort');
    expect(fState.effortMode).toBe('extra_effort');

    // Camp diminishing returns + Ring Rust + Clinic healing
    expect(getCampEfficiencyMult(0)).toBe(1.0);
    expect(getCampEfficiencyMult(3)).toBe(0.7);
    expect(getCampEfficiencyMult(5)).toBe(0.45);
    expect(getCampEfficiencyMult(7)).toBe(0.2);

    let career = createDefaultCareer();
    let f = { ...fit, injuries: generatePostMatchInjuries({ headHealth: 40, bodyHealth: 50, legHealth: 75, wasKnockedDown: true, wasSubmitted: false, extraEffortTicksUsed: 2 }) };
    expect(f.injuries.length).toBeGreaterThanOrEqual(2);
    const maxDaysBefore = Math.max(...f.injuries.map((i) => i.daysRemaining));

    const clinicRes = executeTrainingSession(f, career, 'medical_clinic');
    expect(clinicRes.career.campFunds).toBe(1200 - 450);
    const maxDaysAfter = clinicRes.fighter.injuries!.length
      ? Math.max(...clinicRes.fighter.injuries!.map((i) => i.daysRemaining))
      : 0;
    expect(maxDaysAfter).toBeLessThan(maxDaysBefore);

    // Over-resting triggers Ring Rust warning
    const r1 = executeTrainingSession(fit, career, 'deep_rest_physio');
    const r2 = executeTrainingSession(r1.fighter, r1.career, 'deep_rest_physio');
    expect(isRingRustActive(r2.career)).toBe(true);
  });
});
