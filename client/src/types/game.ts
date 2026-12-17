// ============================================================================
// DFC: DARK FIGHT CHAMPIONSHIP — DOMAIN MODELS & STRICT TYPES
// ============================================================================

export type MartialArtId =
  | 'boxing'
  | 'muay_thai'
  | 'bjj'
  | 'wrestling'
  | 'kickboxing'
  | 'sambo'
  | 'hybrid';

export type FightPose =
  | 'idle'
  | 'step_in'
  | 'jab'
  | 'cross'
  | 'hook_liver'
  | 'uppercut'
  | 'low_kick'
  | 'high_kick'
  | 'spinning_kick'
  | 'clinch_knee'
  | 'elbow_slash'
  | 'double_leg'
  | 'suplex_throw'
  | 'ground_pound'
  | 'submission_lock'
  | 'sprawl_defend'
  | 'high_guard'
  | 'hit_stagger'
  | 'knocked_down'
  | 'victory';

export type DietPlanId = 'balanced_clean' | 'strict_cut' | 'lean_protein' | 'hyper_bulk';

export type TrainingSessionId =
  | 'hypertrophy_weights'
  | 'vo2_cardio'
  | 'pad_striking'
  | 'mat_grappling'
  | 'wrestling_cage'
  | 'deep_rest_physio'
  | 'ice_bath_sleep'
  | 'medical_clinic';

export type EffortIntensityMode = 'conserve' | 'normal' | 'extra_effort';

export type FighterFaceStyle = 'classic_athletic' | 'broad_heavy' | 'sharp_lean' | 'veteran';

export interface FighterInjury {
  id: string;
  zone: 'head' | 'body' | 'legs' | 'shoulder';
  nameTr: string;
  severity: 'minor' | 'moderate' | 'severe';
  daysRemaining: number;
  totalDays: number;
  statPenaltySummary: string;
}

export interface MatchDamageSummary {
  headHealth: number;
  bodyHealth: number;
  legHealth: number;
  wasKnockedDown: boolean;
  wasSubmitted: boolean;
  extraEffortTicksUsed: number;
}

export type CornerTacticId =
  | 'balanced'
  | 'blitz_ko'
  | 'chop_legs'
  | 'cage_wrestle'
  | 'counter_guard';

export type BetweenRoundActionId = 'ice_adrenaline' | 'deep_oxygen' | 'spot_weakness';

export type OrganizationTier = 1 | 2 | 3;

export type OpponentArchetype =
  | 'brawler'
  | 'muay_thai_clincher'
  | 'dagestan_wrestler'
  | 'bjj_specialist'
  | 'counter_sniper'
  | 'hybrid_champion'
  | 'sambo_specialist'
  | 'kickboxing_prodigy';

export interface FighterStats {
  striking: number;   // 20 - 100
  grappling: number;  // 20 - 100
  wrestling: number;  // 20 - 100
  cardio: number;     // 20 - 100
  chin: number;       // 20 - 100
  speed: number;      // 20 - 100
}

export type FighterOutfitStyle =
  | 'shirtless'
  | 'street_hoodie'
  | 'rashguard'
  | 'muay_mongkhon'
  | 'sambo_kurtka';

export type FighterHeadAccessory =
  | 'both'
  | 'red_headband'
  | 'nose_bandage'
  | 'beard_only'
  | 'beard_headband'
  | 'goatee_only'
  | 'goatee_headband'
  | 'none';

export interface FighterCosmetics {
  skinTone: string;
  hairStyle:
    | 'buzz'
    | 'mullet'
    | 'braids'
    | 'bald'
    | 'spiky'
    | 'topknot'
    | 'mohawk'
    | 'dreads'
    | 'afro_fade'
    | 'undercut_slick'
    | 'curly_crop';
  hairColor: string;
  faceStyle?: FighterFaceStyle;
  tattooStyle:
    | 'none'
    | 'chest_script'
    | 'full_sleeve'
    | 'tribal_back'
    | 'irezumi_torso'
    | 'wolf_chest'
    | 'cyber_ink'
    | 'dagestan_eagle';
  shortsStyle:
    | 'muay_web'
    | 'mexican_mma'
    | 'vale_tudo'
    | 'terracotta_kb'
    | 'noir_gold'
    | 'tiger_thai'
    | 'camo_cage'
    | 'samurai_oni';
  shortsPrimaryColor: string;
  shortsAccentColor: string;
  gloveColor: string;
  walkoutHoodie: boolean;
  outfitStyle?: FighterOutfitStyle;
  headAccessory?: FighterHeadAccessory;
}

export interface SkillAiEffect {
  moveName: string;
  pose: FightPose;
  range: 'standup' | 'clinch' | 'ground';
  baseDamage: number;
  staminaCost: number;
  triggerWeight: number;
  knockdownChance?: number;
  takedownChance?: number;
  submissionChance?: number;
  defenseBonus?: number;
  counterBonus?: number;
  legDamageBonus?: number;
}

export interface SkillNode {
  id: string;
  name: string;
  art: MartialArtId;
  tier: 1 | 2 | 3 | 4;
  costSp: number;
  prereqs: string[];
  statReq?: Partial<FighterStats>;
  minMusclePct?: number;
  maxMusclePct?: number;
  description: string;
  gameplayImpact: string;
  aiEffect: SkillAiEffect;
  gridX: number; // 0..100 SVG web coordinate
  gridY: number; // 0..100 SVG web coordinate
}

export interface FighterProfile {
  id: string;
  name: string;
  nickname: string;
  stance: 'orthodox' | 'southpaw';
  heightCm: number;
  naturalWeightKg: number;
  weightKg: number;
  reachCm: number;
  musclePct: number;
  bodyFatPct: number;
  restPct: number;
  cnsFatigue: number;
  activeDiet: DietPlanId;
  skillPoints: number;
  skillMasteryXp: number;
  unlockedSkills: string[];
  stats: FighterStats;
  cosmetics: FighterCosmetics;
  injuries?: FighterInjury[];
  ageYears?: number;
}

export interface OpponentFighter {
  id: string;
  name: string;
  nickname: string;
  orgTier: OrganizationTier;
  kind: 'side' | 'ranked' | 'champion';
  rank?: number; // 1..5 for ranked, 0 for champion
  requiredReputation: number;
  rewardSp: number;
  rewardRep: number;
  archetype: OpponentArchetype;
  heightCm: number;
  weightKg: number;
  musclePct: number;
  bodyFatPct: number;
  stance: 'orthodox' | 'southpaw';
  unlockedSkills: string[];
  stats: FighterStats;
  cosmetics: FighterCosmetics;
  scoutReport: string;
  coachCounterTip: string;
}

export interface MatchRecord {
  id: string;
  day: number;
  mode: 'story_side' | 'story_ranked' | 'story_title' | 'online_pvp';
  orgTier: OrganizationTier;
  opponentName: string;
  result: 'WIN' | 'LOSS';
  method: 'KO/TKO' | 'SUBMISSION' | 'DECISION';
  round: number;
  timeFormatted: string;
  earnedSp: number;
  reputationDelta: number;
  relegated: boolean;
  beltChange: 'NONE' | 'WON_BELT' | 'LOST_BELT';
}

export interface CareerState {
  currentOrgTier: OrganizationTier;
  leagueReputation: number;
  currentRank: number; // 6 = unranked, 5..1 = ranked, 0 = champion
  holdsBelt: boolean;
  beltsHeldHistory: OrganizationTier[];
  consecutiveLosses: number;
  relegationCount: number;
  careerDay: number;
  wins: number;
  losses: number;
  koWins: number;
  subWins: number;
  defeatedOpponentIds: string[];
  matchHistory: MatchRecord[];
  onlineElo: number;
  onlineWins: number;
  onlineLosses: number;
  campFunds?: number;
  sessionsSinceLastFight?: number;
  consecutiveRestSessions?: number;
  daysSinceLastFight?: number;
  lastAlertBanner?: {
    type: 'relegation' | 'promotion' | 'belt_won' | 'belt_lost' | 'injury';
    title: string;
    detail: string;
  };
}

export interface CombatFighterRuntime {
  name: string;
  nickname: string;
  hp: number;
  maxHp: number;
  headHealth: number;
  bodyHealth: number;
  legHealth: number;
  stamina: number;
  maxStamina: number;
  pose: FightPose;
  xPos: number; // -2.4 to +2.4 in 2.5D cage space
  isGrounded: boolean;
  subProgress: number; // 0..100
  critFocusBonus: number;
  roundsScore: number[];
  liveWounds?: string[];
  bruiseLevel?: number;
  cutLevel?: number;
  grappleExertionMult?: number;
  ringRustActive?: boolean;
}

export interface FightEventLog {
  id: string;
  round: number;
  clockSec: number;
  actor: 'player' | 'opponent' | 'referee' | 'coach';
  bannerTag?: string; // e.g. "SÜRE | 0:58", "YERDE!", "NAKAVT!", "KİLİTLEME!"
  text: string;
  isCritical?: boolean;
}
