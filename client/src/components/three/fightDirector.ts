// ============================================================================
// DFC v4.0 — THREE.JS AUTONOMOUS FIGHT & PAIRED GRAPPLING DIRECTOR
// ============================================================================
// Drives two Blender 5.3 rigged cel-3D fighters with:
//   1. Exact 50-clip choreography (striking, defense, hit reactions, locomotion)
//   2. True Paired Wrestling & Grappling locking (Attacker + Defender snapped to
//      exact shared pairDistance & synced clip playback: Clinch, DoubleLeg,
//      Sprawl, BodyLockSlam, GroundPound, Armbar, GuillotineChoke!)
//   3. Continuous living cage footwork (circling, stalking, feinting)
//   4. Synchronized impact-frame Hitstop freeze + Smear Arc + Dust Puffs +
//      Comic Onomatopoeia bursts ("GÜM!", "ÇAT!", "YERDE!", "KİLİTLEME!")
//   5. GPU Morph Targets (Muscle / Fat / Lean) applied organically to Body, Shorts,
//      Hoodie, and their normal-extruded ink outline shells!
// ============================================================================
import * as THREE from 'three';
import type { FighterFaceStyle, FightPose } from '../../types/game';
import { sfxEngine } from '../../engine/sfxEngine';

export interface ClipMeta {
  duration: number;
  impactTime: number;
  isLoop: boolean;
  category: string;
  pairDistance: number;
  pairedWith: string | null;
}

export interface DirectedFighterActor {
  wrapper: THREE.Group;
  mixer: THREE.AnimationMixer;
  actions: Map<string, THREE.AnimationAction>;
  morphMeshes: THREE.SkinnedMesh[];
  currentClip: string;
  clipElapsed: number;
  clipDuration: number;
  clipIsLoop: boolean;
  pendingImpactFired: boolean;
  pendingImpactTime: number;
}

export interface ComicImpactPopup {
  text: string;
  color: string;
  xPct: number;
  yPct: number;
  id: number;
}

export interface PairedClipSpec {
  atkClip: string;
  defClip: string;
  pairDist: number;
  impactTime: number;
  comicWord: string;
  comicColor: string;
  sfx: 'slam' | 'punch' | 'kick' | 'block';
  impactHeight: number;
}

export const PAIRED_POSE_MAP: Partial<Record<FightPose, PairedClipSpec>> = {
  clinch_knee: {
    atkClip: 'ClinchKnee_Atk',
    defClip: 'ClinchKnee_Def',
    pairDist: 0.64,
    impactTime: 0.375,
    comicWord: 'DİZ! ÇAT!',
    comicColor: '#f59e0b',
    sfx: 'kick',
    impactHeight: 1.04,
  },
  double_leg: {
    atkClip: 'DoubleLeg_Atk',
    defClip: 'DoubleLeg_Def',
    pairDist: 1.10,
    impactTime: 0.875,
    comicWord: 'YERDE! GÜM!',
    comicColor: '#06b6d4',
    sfx: 'slam',
    impactHeight: 0.28,
  },
  suplex_throw: {
    atkClip: 'BodyLockSlam_Atk',
    defClip: 'BodyLockSlam_Def',
    pairDist: 0.72,
    impactTime: 0.875,
    comicWord: 'SUPLEX! BOOM!',
    comicColor: '#e11d48',
    sfx: 'slam',
    impactHeight: 0.32,
  },
  sprawl_defend: {
    atkClip: 'SprawlDefend_Atk',
    defClip: 'SprawlDefend_Def',
    pairDist: 1.10,
    impactTime: 0.50,
    comicWord: 'SPRAWL! BLOK!',
    comicColor: '#10b981',
    sfx: 'block',
    impactHeight: 0.52,
  },
  ground_pound: {
    atkClip: 'GroundPound_Atk',
    defClip: 'GroundPound_Def',
    pairDist: 0.78,
    impactTime: 0.375,
    comicWord: 'G&P! KÜT!',
    comicColor: '#e11d48',
    sfx: 'punch',
    impactHeight: 0.36,
  },
  submission_lock: {
    atkClip: 'Armbar_Atk',
    defClip: 'Armbar_Def',
    pairDist: 0.85,
    impactTime: 0.708,
    comicWord: 'KİLİTLEME!',
    comicColor: '#a855f7',
    sfx: 'block',
    impactHeight: 0.42,
  },
};

export interface SoloMoveSpec {
  clip: string;
  strikeDist: number;
  impactTime: number;
  impactHeight: number;
  reactionClip: string;
  comicWord: string;
  comicColor: string;
  sfx: 'punch' | 'kick' | 'block';
  isAttack: boolean;
}

export function resolveSoloMoveSpec(pose: FightPose, variantSeed: number): SoloMoveSpec {
  const mod3 = variantSeed % 3;
  const alt = variantSeed % 2 === 1;
  switch (pose) {
    case 'jab':
      return {
        clip: alt ? 'Combo_JabCrossHook' : 'Jab',
        strikeDist: 1.02,
        impactTime: alt ? 0.50 : 0.20,
        impactHeight: 1.50,
        reactionClip: 'HitHead',
        comicWord: alt ? '1-2-3 KOMBO!' : 'JAP!',
        comicColor: alt ? '#ffbe0b' : '#f8fafc',
        sfx: 'punch',
        isAttack: true,
      };
    case 'cross':
      return {
        clip:
          variantSeed % 4 === 3
            ? 'SlipCrossCounter'
            : mod3 === 2
              ? 'SupermanPunch'
              : mod3 === 1
                ? 'Overhand'
                : 'Cross',
        strikeDist: variantSeed % 4 === 3 ? 0.96 : mod3 === 2 ? 1.24 : 1.04,
        impactTime: variantSeed % 4 === 3 ? 0.42 : mod3 === 2 ? 0.43 : mod3 === 1 ? 0.36 : 0.26,
        impactHeight: 1.52,
        reactionClip: mod3 === 2 ? 'HitStagger' : 'HitHead',
        comicWord:
          variantSeed % 4 === 3
            ? 'SLİP KONTRA!'
            : mod3 === 2
              ? 'SUPERMAN PUNCH!'
              : mod3 === 1
                ? 'BOMB! GÜM!'
                : 'KROS! ÇAT!',
        comicColor: variantSeed % 4 === 3 ? '#06b6d4' : '#e11d48',
        sfx: 'punch',
        isAttack: true,
      };
    case 'hook_liver':
      return {
        clip: alt ? 'LeadHook' : 'LiverHook',
        strikeDist: 0.90,
        impactTime: alt ? 0.28 : 0.32,
        impactHeight: alt ? 1.50 : 1.12,
        reactionClip: alt ? 'HitHead' : 'HitBody',
        comicWord: alt ? 'KROŞE!' : 'KARACİĞER!',
        comicColor: '#f59e0b',
        sfx: 'punch',
        isAttack: true,
      };
    case 'uppercut':
      return {
        clip: mod3 === 2 ? 'DuckUppercut' : alt ? 'RearHook' : 'Uppercut',
        strikeDist: 0.88,
        impactTime: mod3 === 2 ? 0.40 : 0.32,
        impactHeight: 1.56,
        reactionClip: 'HitHead',
        comicWord: mod3 === 2 ? 'EĞİL + APARKAT!' : 'APARKAT!',
        comicColor: '#e11d48',
        sfx: 'punch',
        isAttack: true,
      };
    case 'elbow_slash':
      return {
        clip: alt ? 'SpinningElbow' : 'ElbowSlash',
        strikeDist: 0.82,
        impactTime: alt ? 0.42 : 0.28,
        impactHeight: 1.52,
        reactionClip: 'HitHead',
        comicWord: 'DİRSEK! KES!',
        comicColor: '#e11d48',
        sfx: 'kick',
        isAttack: true,
      };
    case 'low_kick':
      return {
        clip: alt ? 'Combo_OneTwoLowKick' : 'LowKick',
        strikeDist: 1.12,
        impactTime: alt ? 0.66 : 0.36,
        impactHeight: 0.46,
        reactionClip: 'HitLeg',
        comicWord: alt ? '1-2 LOW KİCK!' : 'KAVAL! ŞAK!',
        comicColor: '#f59e0b',
        sfx: 'kick',
        isAttack: true,
      };
    case 'high_kick':
      return {
        clip: mod3 === 2 ? 'Combo_CrossBodyKick' : mod3 === 1 ? 'QuestionMarkKick' : 'HighKick',
        strikeDist: 1.16,
        impactTime: mod3 === 2 ? 0.56 : mod3 === 1 ? 0.50 : 0.42,
        impactHeight: mod3 === 2 ? 1.16 : 1.54,
        reactionClip: mod3 === 2 ? 'HitBody' : 'HitHead',
        comicWord: mod3 === 2 ? 'KROS + TEKME!' : 'KAFA TEKMESİ!',
        comicColor: '#e11d48',
        sfx: 'kick',
        isAttack: true,
      };
    case 'spinning_kick':
      return {
        clip: mod3 === 2 ? 'SpinningBackFist' : mod3 === 1 ? 'BodyKick' : 'SpinningWheelKick',
        strikeDist: mod3 === 2 ? 0.98 : 1.16,
        impactTime: mod3 === 2 ? 0.43 : mod3 === 1 ? 0.40 : 0.54,
        impactHeight: mod3 === 1 ? 1.10 : 1.50,
        reactionClip: 'HitStagger',
        comicWord: mod3 === 2 ? 'DÖNER YUMRUK!' : 'DÖNER TEKME!',
        comicColor: '#06b6d4',
        sfx: mod3 === 2 ? 'punch' : 'kick',
        isAttack: true,
      };
    case 'step_in':
      return {
        clip: 'TeepPush',
        strikeDist: 1.14,
        impactTime: 0.333,
        impactHeight: 1.08,
        reactionClip: 'HitBody',
        comicWord: 'TEEP!',
        comicColor: '#f8fafc',
        sfx: 'kick',
        isAttack: true,
      };
    case 'high_guard':
      return {
        clip: alt ? 'SlipRight' : 'HighGuardBlock',
        strikeDist: 1.25,
        impactTime: 0.22,
        impactHeight: 1.44,
        reactionClip: 'IdleGuard',
        comicWord: 'BLOK!',
        comicColor: '#06b6d4',
        sfx: 'block',
        isAttack: false,
      };
    case 'hit_stagger':
      return {
        clip: 'HitStagger',
        strikeDist: 1.25,
        impactTime: 0.25,
        impactHeight: 1.45,
        reactionClip: 'IdleGuard',
        comicWord: 'SARSILDI!',
        comicColor: '#f59e0b',
        sfx: 'punch',
        isAttack: false,
      };
    case 'knocked_down':
      return {
        clip: 'KnockdownKO',
        strikeDist: 1.30,
        impactTime: 0.60,
        impactHeight: 0.30,
        reactionClip: 'Victory',
        comicWord: 'NAKAVT!!',
        comicColor: '#e11d48',
        sfx: 'kick',
        isAttack: false,
      };
    case 'victory':
      return {
        clip: 'Victory',
        strikeDist: 1.50,
        impactTime: 0.50,
        impactHeight: 1.60,
        reactionClip: 'KnockdownKO',
        comicWord: 'ŞAMPİYON!',
        comicColor: '#f59e0b',
        sfx: 'block',
        isAttack: false,
      };
    default:
      return {
        clip: 'IdleGuard',
        strikeDist: 1.38,
        impactTime: 0.0,
        impactHeight: 1.2,
        reactionClip: 'IdleGuard',
        comicWord: '',
        comicColor: '#ffffff',
        sfx: 'block',
        isAttack: false,
      };
  }
}

/**
 * Computes physically accurate GPU Morph Target weights (Muscle, Fat, Lean)
 * from coach stats so cardio slims the character and weights build real muscle!
 */
export function computeMorphWeights(musclePct: number, bodyFatPct: number): {
  Muscle: number;
  Fat: number;
  Lean: number;
} {
  const muscle = Math.max(0, Math.min(1, (musclePct - 35) / 18));
  const fat = Math.max(0, Math.min(1, (bodyFatPct - 14.5) / 14));
  const rawLean = Math.max(0, Math.min(1, (13.5 - bodyFatPct) / 7));
  const lean = rawLean * (1 - muscle * 0.45);
  return { Muscle: muscle, Fat: fat, Lean: lean };
}

export function applyMorphWeightsToMeshes(
  morphMeshes: THREE.SkinnedMesh[],
  musclePct: number,
  bodyFatPct: number,
  faceStyle: FighterFaceStyle = 'classic_athletic'
): void {
  const weights = computeMorphWeights(musclePct, bodyFatPct);
  for (const sm of morphMeshes) {
    const dict = sm.morphTargetDictionary;
    const infl = sm.morphTargetInfluences;
    if (!dict || !infl) continue;
    if (dict.Muscle !== undefined) infl[dict.Muscle] = weights.Muscle;
    if (dict.Fat !== undefined) infl[dict.Fat] = weights.Fat;
    if (dict.Lean !== undefined) infl[dict.Lean] = weights.Lean;
    if (dict.Face_BroadHeavy !== undefined) infl[dict.Face_BroadHeavy] = faceStyle === 'broad_heavy' ? 1 : 0;
    if (dict.Face_SharpLean !== undefined) infl[dict.Face_SharpLean] = faceStyle === 'sharp_lean' ? 1 : 0;
    if (dict.Face_Veteran !== undefined) infl[dict.Face_Veteran] = faceStyle === 'veteran' ? 1 : 0;
  }
}

/**
 * Play a clip smoothly on a DirectedFighterActor with snappy fighting-game crossfade.
 */
export function playActorClip(
  actor: DirectedFighterActor,
  clipName: string,
  forceRestart: boolean,
  isLoop: boolean,
  fadeSec = 0.07
): void {
  const nextAct = actor.actions.get(clipName) ?? actor.actions.get('IdleGuard');
  if (!nextAct) return;
  const resolvedName = nextAct.getClip().name;

  if (!forceRestart && actor.currentClip === resolvedName && isLoop) {
    return;
  }

  const prevAct = actor.actions.get(actor.currentClip);
  nextAct.enabled = true;
  nextAct.setLoop(isLoop ? THREE.LoopRepeat : THREE.LoopOnce, isLoop ? Infinity : 1);
  nextAct.clampWhenFinished = !isLoop;
  nextAct.reset().play();

  if (prevAct && prevAct !== nextAct) {
    prevAct.crossFadeTo(nextAct, fadeSec, false);
  }

  actor.currentClip = resolvedName;
  actor.clipElapsed = 0;
  actor.clipDuration = nextAct.getClip().duration || 0.8;
  actor.clipIsLoop = isLoop;
}

/**
 * Stateful Real-Time Fight Choreographer:
 * Smoothly blends world positions, cage circling angle, paired grappling lock,
 * attack->reaction impact timing, 4-frame Hitstop freeze, smear VFX & camera shake!
 */
export class DfcFightDirector {
  public orbitAngle = 0; // Slow living cage circling angle (radians)
  public centerPos = new THREE.Vector2(0, 0);
  public currentSeparation = 1.42;
  public targetSeparation = 1.42;
  public pairedActive = false;
  public pairedAttacker: 'player' | 'opponent' | null = null;
  public pairedTimer = 0;
  public hitstopFrames = 0;
  public cameraShake = 0;
  public cameraZoomPunch = 0;
  public vfxTimer = 0;
  public vfxPos = new THREE.Vector3(0, 1.3, 0);
  public vfxColor = 0xe11d48;
  public steppedAccumulator = 0;

  private lastSignature = '';
  private seqCounter = 0;

  public onImpactPopup?: (popup: ComicImpactPopup) => void;

  public syncState(
    pActor: DirectedFighterActor,
    oActor: DirectedFighterActor,
    pPose: FightPose,
    oPose: FightPose,
    pGrounded: boolean,
    oGrounded: boolean,
    exchangeSeq: number,
    pStaminaRatio = 1.0,
    oStaminaRatio = 1.0
  ): void {
    const sig = `${exchangeSeq}:${pPose}:${oPose}:${pGrounded}:${oGrounded}`;
    if (sig === this.lastSignature) return;
    this.lastSignature = sig;
    this.seqCounter++;

    // 1. Check Knockout / Victory terminal states first!
    if (pPose === 'knocked_down' || oPose === 'knocked_down') {
      this.pairedActive = false;
      this.targetSeparation = 1.35;
      if (pPose === 'knocked_down') {
        playActorClip(pActor, 'KnockdownKO', true, false, 0.06);
        playActorClip(oActor, 'Victory', true, true, 0.14);
      } else {
        playActorClip(oActor, 'KnockdownKO', true, false, 0.06);
        playActorClip(pActor, 'Victory', true, true, 0.14);
      }
      this.triggerImpactEffect('NAKAVT!!', '#e11d48', 0.5, 'kick', true);
      sfxEngine.playKoImpact();
      return;
    }

    // 2. Check Synchronized Paired Grappling & Wrestling!
    const pPaired = PAIRED_POSE_MAP[pPose];
    const oPaired = PAIRED_POSE_MAP[oPose];

    if (pPaired || oPaired) {
      const attackerIsPlayer = Boolean(pPaired);
      const activePose = attackerIsPlayer ? pPose : oPose;
      let spec = (attackerIsPlayer ? pPaired : oPaired)!;

      // Rich v6.0 80-Clip Paired Grappling, Wall-Wrestle, Scrambles & Submissions!
      if (activePose === 'clinch_knee' && !pGrounded && !oGrounded) {
        const clinVar = this.seqCounter % 3;
        if (clinVar === 1) {
          spec = {
            atkClip: 'FlyingKnee_Atk',
            defClip: 'FlyingKnee_Def',
            pairDist: 1.32,
            impactTime: 0.50,
            comicWord: 'UÇAN DİZ! BOOM!',
            comicColor: '#e11d48',
            sfx: 'kick',
            impactHeight: 1.42,
          };
        } else if (clinVar === 2) {
          spec = {
            atkClip: 'ClinchUppercut_Atk',
            defClip: 'ClinchUppercut_Def',
            pairDist: 0.62,
            impactTime: 0.36,
            comicWord: 'KLİNÇ APARKAT!',
            comicColor: '#f59e0b',
            sfx: 'punch',
            impactHeight: 1.48,
          };
        }
      } else if (activePose === 'double_leg') {
        const dlVar = this.seqCounter % 3;
        if (dlVar === 1) {
          spec = {
            atkClip: 'SingleLeg_Atk',
            defClip: 'SingleLeg_Def',
            pairDist: 1.05,
            impactTime: 0.72,
            comicWord: 'TEK BACAK! YERDE!',
            comicColor: '#06b6d4',
            sfx: 'slam',
            impactHeight: 0.30,
          };
        } else if (dlVar === 2) {
          spec = {
            atkClip: 'WallWrestle_Atk',
            defClip: 'WallWrestle_Def',
            pairDist: 0.64,
            impactTime: 0.62,
            comicWord: 'TEL ÖRGÜ BASKISI!',
            comicColor: '#06b6d4',
            sfx: 'slam',
            impactHeight: 0.90,
          };
        }
      } else if (activePose === 'sprawl_defend' && this.seqCounter % 2 === 1) {
        spec = {
          atkClip: 'TakedownScramble_Atk',
          defClip: 'TakedownScramble_Def',
          pairDist: 0.92,
          impactTime: 0.55,
          comicWord: 'KAPIŞMA! SCRAMBLE!',
          comicColor: '#10b981',
          sfx: 'slam',
          impactHeight: 0.55,
        };
      } else if (activePose === 'suplex_throw' && this.seqCounter % 2 === 1) {
        spec = {
          atkClip: 'HipThrow_Atk',
          defClip: 'HipThrow_Def',
          pairDist: 0.68,
          impactTime: 0.90,
          comicWord: 'HARAI GOSHI! GÜM!',
          comicColor: '#ffbe0b',
          sfx: 'slam',
          impactHeight: 0.34,
        };
      } else if (activePose === 'ground_pound') {
        const gpVar = this.seqCounter % 3;
        if (gpVar === 1) {
          spec = {
            atkClip: 'GuardPass_Atk',
            defClip: 'GuardPass_Def',
            pairDist: 0.78,
            impactTime: 0.58,
            comicWord: 'GARD GEÇİŞİ! MOUNT!',
            comicColor: '#06b6d4',
            sfx: 'slam',
            impactHeight: 0.40,
          };
        } else if (gpVar === 2) {
          spec = {
            atkClip: 'GroundEscape_Atk',
            defClip: 'GroundEscape_Def',
            pairDist: 0.78,
            impactTime: 0.55,
            comicWord: 'YERDEN KAÇIŞ!',
            comicColor: '#10b981',
            sfx: 'block',
            impactHeight: 0.52,
          };
        }
      } else if (activePose === 'submission_lock') {
        const subVar = this.seqCounter % 5;
        if (subVar === 1 && !pGrounded && !oGrounded) {
          spec = {
            atkClip: 'GuillotineChoke_Atk',
            defClip: 'GuillotineChoke_Def',
            pairDist: 0.66,
            impactTime: 0.60,
            comicWord: 'GİYOTİN BOĞMA!',
            comicColor: '#a855f7',
            sfx: 'block',
            impactHeight: 1.18,
          };
        } else if (subVar === 2) {
          spec = {
            atkClip: 'RearNakedChoke_Atk',
            defClip: 'RearNakedChoke_Def',
            pairDist: 0.42,
            impactTime: 0.72,
            comicWord: 'ARKADAN BOĞMA (RNC)!',
            comicColor: '#a855f7',
            sfx: 'block',
            impactHeight: 0.72,
          };
        } else if (subVar === 3) {
          spec = {
            atkClip: 'TriangleChoke_Atk',
            defClip: 'TriangleChoke_Def',
            pairDist: 0.82,
            impactTime: 0.72,
            comicWord: 'ÜÇGEN BOĞMA!',
            comicColor: '#a855f7',
            sfx: 'block',
            impactHeight: 0.48,
          };
        } else if (subVar === 4) {
          spec = {
            atkClip: 'KimuraLock_Atk',
            defClip: 'KimuraLock_Def',
            pairDist: 0.72,
            impactTime: 0.70,
            comicWord: 'KİMURO KOL KİLİDİ!',
            comicColor: '#a855f7',
            sfx: 'block',
            impactHeight: 0.48,
          };
        }
      }

      this.pairedActive = true;
      this.pairedAttacker = attackerIsPlayer ? 'player' : 'opponent';
      this.targetSeparation = spec.pairDist;

      const atkActor = attackerIsPlayer ? pActor : oActor;
      const defActor = attackerIsPlayer ? oActor : pActor;

      playActorClip(atkActor, spec.atkClip, true, false, 0.07);
      playActorClip(defActor, spec.defClip, true, false, 0.07);

      atkActor.pendingImpactFired = false;
      atkActor.pendingImpactTime = spec.impactTime;
      this.pairedTimer = Math.max(atkActor.clipDuration, 0.9);
      this.queueImpactMeta(spec.comicWord, spec.comicColor, spec.impactHeight, spec.sfx);
      return;
    }

    // 3. Persistent Ground Control idle when fighters remain on the mat
    if (pGrounded || oGrounded) {
      this.pairedActive = true;
      this.pairedAttacker = oGrounded ? 'player' : 'opponent';
      this.targetSeparation = 0.78;
      const topActor = oGrounded ? pActor : oActor;
      const botActor = oGrounded ? oActor : pActor;
      playActorClip(topActor, 'GroundTopIdle', false, true, 0.12);
      playActorClip(botActor, 'GroundBottomGuard', false, true, 0.12);
      return;
    }

    // 4. Standup Striking & Defense Exchange
    this.pairedActive = false;
    this.pairedAttacker = null;

    const pSpec = resolveSoloMoveSpec(pPose, this.seqCounter);
    const oSpec = resolveSoloMoveSpec(oPose, this.seqCounter + 1);

    if (pSpec.isAttack && !oSpec.isAttack) {
      this.targetSeparation = pSpec.strikeDist;
      playActorClip(pActor, pSpec.clip, true, false, 0.05);
      pActor.pendingImpactFired = false;
      pActor.pendingImpactTime = pSpec.impactTime;

      const defClip =
        oPose === 'high_guard'
          ? pPose === 'low_kick'
            ? 'LegKickCheck'
            : this.seqCounter % 3 === 0
              ? 'SlipLeft'
              : 'HighGuardBlock'
          : pSpec.reactionClip;
      playActorClip(oActor, defClip, true, false, 0.06);
      this.queueImpactMeta(
        oPose === 'high_guard' ? 'BLOK!' : pSpec.comicWord,
        oPose === 'high_guard' ? '#06b6d4' : pSpec.comicColor,
        pSpec.impactHeight,
        oPose === 'high_guard' ? 'block' : pSpec.sfx
      );
    } else if (oSpec.isAttack && !pSpec.isAttack) {
      this.targetSeparation = oSpec.strikeDist;
      playActorClip(oActor, oSpec.clip, true, false, 0.05);
      oActor.pendingImpactFired = false;
      oActor.pendingImpactTime = oSpec.impactTime;

      const defClip =
        pPose === 'high_guard'
          ? oPose === 'low_kick'
            ? 'LegKickCheck'
            : this.seqCounter % 3 === 0
              ? 'SlipRight'
              : 'HighGuardBlock'
          : oSpec.reactionClip;
      playActorClip(pActor, defClip, true, false, 0.06);
      this.queueImpactMeta(
        pPose === 'high_guard' ? 'BLOK!' : oSpec.comicWord,
        pPose === 'high_guard' ? '#06b6d4' : oSpec.comicColor,
        oSpec.impactHeight,
        pPose === 'high_guard' ? 'block' : oSpec.sfx
      );
    } else if (pSpec.isAttack && oSpec.isAttack) {
      // Simultaneous trade in the pocket!
      this.targetSeparation = Math.min(pSpec.strikeDist, oSpec.strikeDist);
      playActorClip(pActor, pSpec.clip, true, false, 0.05);
      playActorClip(oActor, oSpec.clip, true, false, 0.05);
      pActor.pendingImpactFired = false;
      pActor.pendingImpactTime = pSpec.impactTime;
      this.queueImpactMeta('ÇİFT DARBE!', '#f59e0b', 1.45, 'punch');
    } else {
      // Neutral footwork & circling (or ExhaustedIdle when stamina < 25%!)
      this.targetSeparation = 1.46 + Math.sin(this.seqCounter * 1.3) * 0.14;
      const moveChoices = ['IdleGuard', 'StepForward', 'CircleLeft', 'CircleRight', 'StepBack'];
      const pIdle = pStaminaRatio < 0.25 ? 'ExhaustedIdle' : moveChoices[this.seqCounter % moveChoices.length];
      const oIdle = oStaminaRatio < 0.25 ? 'ExhaustedIdle' : moveChoices[(this.seqCounter + 2) % moveChoices.length];
      playActorClip(pActor, pIdle, false, true, 0.12);
      playActorClip(oActor, oIdle, false, true, 0.12);
    }
  }

  private queuedImpact: {
    word: string;
    color: string;
    height: number;
    sfx: 'slam' | 'punch' | 'kick' | 'block';
  } | null = null;

  private queueImpactMeta(
    word: string,
    color: string,
    height: number,
    sfx: 'slam' | 'punch' | 'kick' | 'block'
  ) {
    this.queuedImpact = { word, color, height, sfx };
  }

  private triggerImpactEffect(
    word: string,
    color: string,
    height: number,
    sfx: 'slam' | 'punch' | 'kick' | 'block',
    heavy = false
  ) {
    this.hitstopFrames = heavy ? 5 : 3;
    this.cameraShake = heavy ? 0.12 : 0.065;
    this.cameraZoomPunch = heavy ? 0.24 : 0.10;
    this.vfxTimer = 0.22;
    this.vfxPos.set(this.centerPos.x, height, this.centerPos.y);
    this.vfxColor = new THREE.Color(color).getHex();

    if (sfx === 'slam') sfxEngine.playCanvasSlam();
    else if (sfx === 'kick') sfxEngine.playKickCrack();
    else if (sfx === 'punch') sfxEngine.playPunchHit(heavy);
    else sfxEngine.playBlockThump();

    if (word && this.onImpactPopup) {
      this.onImpactPopup({
        text: word,
        color,
        xPct: 46 + (Math.random() - 0.5) * 14,
        yPct: height < 0.6 ? 62 : 28 + (Math.random() - 0.5) * 12,
        id: Date.now() + Math.floor(Math.random() * 999),
      });
    }
  }

  public update(
    rawDt: number,
    pActor: DirectedFighterActor,
    oActor: DirectedFighterActor,
    pSpeedMult: number,
    oSpeedMult: number,
    spiderVerseStepped: boolean
  ): void {
    // 1. Spider-Verse Hitstop Impact Freeze!
    if (this.hitstopFrames > 0) {
      this.hitstopFrames--;
      this.cameraShake *= 0.90;
      this.vfxTimer = Math.max(0, this.vfxTimer - rawDt * 0.4);
      return;
    }

    // 2. Optional Spider-Verse "On Twos" 12fps Stepped Animation Rhythms!
    let animDt = rawDt;
    if (spiderVerseStepped) {
      this.steppedAccumulator += rawDt;
      const step = 1 / 14; // Snappy stylized 14fps comic cadence
      if (this.steppedAccumulator < step) {
        animDt = 0;
      } else {
        animDt = this.steppedAccumulator;
        this.steppedAccumulator = 0;
      }
    }

    // 3. Living Cage Footwork Circling & Exact Distance Convergence
    if (!this.pairedActive) {
      this.orbitAngle += rawDt * 0.18;
      // Gentle octagon wandering within safe 1.2m center radius
      this.centerPos.x = Math.sin(this.orbitAngle * 0.7) * 0.48;
      this.centerPos.y = Math.cos(this.orbitAngle * 0.5) * 0.32;
    } else {
      this.pairedTimer = Math.max(0, this.pairedTimer - rawDt);
    }

    const lerpRate = this.pairedActive ? 14.0 : 8.5;
    this.currentSeparation +=
      (this.targetSeparation - this.currentSeparation) * Math.min(1, rawDt * lerpRate);

    const halfD = this.currentSeparation * 0.5;
    // Slight cage orbital rotation around Y so fighters circle dynamically inside the 8-sided Octagon!
    const angle = Math.sin(this.orbitAngle) * 0.28;
    const axisX = Math.cos(angle);
    const axisZ = Math.sin(angle);

    // Attacker/Player stands on -axis side facing +axis; Opponent stands on +axis side facing -axis!
    // In glTF (+Z forward): rotation.y = atan2(dx, dz) points +Z directly along (dx, dz)!
    const pYaw = Math.atan2(axisX, axisZ);
    const oYaw = Math.atan2(-axisX, -axisZ);

    pActor.wrapper.position.set(
      this.centerPos.x - axisX * halfD,
      0,
      this.centerPos.y - axisZ * halfD
    );
    pActor.wrapper.rotation.y = pYaw;

    oActor.wrapper.position.set(
      this.centerPos.x + axisX * halfD,
      0,
      this.centerPos.y + axisZ * halfD
    );
    oActor.wrapper.rotation.y = oYaw;

    // 4. Advance Mixers & Fire Exact Impact-Frame VFX / Hitstop / SFX!
    if (animDt > 0) {
      // Paired clips MUST advance at identical speed so limbs stay 100% locked!
      const syncSpeed = this.pairedActive ? 1.0 : pSpeedMult;
      const oppSpeed = this.pairedActive ? 1.0 : oSpeedMult;
      pActor.mixer.timeScale = syncSpeed;
      oActor.mixer.timeScale = oppSpeed;
      pActor.mixer.update(animDt);
      oActor.mixer.update(animDt);

      for (const actor of [pActor, oActor]) {
        actor.clipElapsed += animDt * actor.mixer.timeScale;
        if (
          !actor.pendingImpactFired &&
          actor.pendingImpactTime > 0 &&
          actor.clipElapsed >= actor.pendingImpactTime
        ) {
          actor.pendingImpactFired = true;
          if (this.queuedImpact) {
            const heavy =
              this.queuedImpact.sfx === 'slam' ||
              this.queuedImpact.sfx === 'kick' ||
              this.queuedImpact.word.includes('GÜM') ||
              this.queuedImpact.word.includes('NAKAVT');
            this.triggerImpactEffect(
              this.queuedImpact.word,
              this.queuedImpact.color,
              this.queuedImpact.height,
              this.queuedImpact.sfx,
              heavy
            );
            this.queuedImpact = null;
          }
        }

        // Smoothly return non-looping standing moves back to IdleGuard when clip finishes
        if (
          !actor.clipIsLoop &&
          actor.clipElapsed >= actor.clipDuration - 0.04 &&
          actor.currentClip !== 'KnockdownKO' &&
          !actor.currentClip.startsWith('DoubleLeg') &&
          !actor.currentClip.startsWith('SingleLeg') &&
          !actor.currentClip.startsWith('HipThrow') &&
          !actor.currentClip.startsWith('GuardPass') &&
          !actor.currentClip.startsWith('BodyLockSlam') &&
          !actor.currentClip.startsWith('Armbar') &&
          !actor.currentClip.startsWith('RearNakedChoke') &&
          !actor.currentClip.startsWith('TriangleChoke') &&
          !actor.currentClip.startsWith('KimuraLock') &&
          !actor.currentClip.startsWith('WallWrestle') &&
          !actor.currentClip.startsWith('TakedownScramble') &&
          !actor.currentClip.startsWith('GroundEscape')
        ) {
          playActorClip(actor, 'IdleGuard', false, true, 0.14);
        }
      }
    }

    // Decay VFX & camera shake smoothly
    this.cameraShake *= Math.pow(0.02, rawDt);
    this.cameraZoomPunch *= Math.pow(0.06, rawDt);
    this.vfxTimer = Math.max(0, this.vfxTimer - rawDt);
  }
}
