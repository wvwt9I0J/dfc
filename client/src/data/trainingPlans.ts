// ============================================================================
// DFC KOÇLUK KAMPI: SADELEŞTİRİLMİŞ 3 SÜTUN (VÜCUT, TEKNİK, DİNLENME)
// - Kardiyo: Belirgin zayıflatır (-%1.2 yağ, kilo düşer), Hareket Kabiliyeti & Hız artırır!
// - Kas İnşası: Güç ve kas oranını (+%1.4 kas) artırır; aşırı kasta (>43%) yavaşlatır!
// ============================================================================
import type { DietPlanId, FighterStats, TrainingSessionId } from '../types/game';

export interface DietPlanConfig {
  id: DietPlanId;
  nameTr: string;
  tag: string;
  description: string;
  fatDeltaPerSession: number;
  muscleDeltaMod: number;
  restRecoveryBonus: number;
}

export const DIET_PLANS: DietPlanConfig[] = [
  {
    id: 'strict_cut',
    nameTr: 'Zayıflama & Alt Sıklet Diyeti',
    tag: 'ZAYIFLA',
    description: 'Hızlı yağ yakımı ve kilo düşüşü sağlar; aşırı kesimde çene dayanıklılığı azalır.',
    fatDeltaPerSession: -1.1,
    muscleDeltaMod: -0.25,
    restRecoveryBonus: -3,
  },
  {
    id: 'balanced_clean',
    nameTr: 'Atletik Denge Beslenmesi',
    tag: 'DENGE',
    description: 'Mevcut sıkleti, refleksleri ve enerji toparlanmasını ideal dengede tutar.',
    fatDeltaPerSession: -0.1,
    muscleDeltaMod: 0.1,
    restRecoveryBonus: 5,
  },
  {
    id: 'lean_protein',
    nameTr: 'Saf Kas & Definisyon',
    tag: 'SAF KAS',
    description: 'Yağı yavaşça düşürürken hareket kabiliyetini bozmadan atletik kas ekler.',
    fatDeltaPerSession: -0.4,
    muscleDeltaMod: 0.4,
    restRecoveryBonus: 2,
  },
  {
    id: 'hyper_bulk',
    nameTr: 'Ağır Kütle Yükleme (Bulk)',
    tag: 'KÜTLE',
    description: 'Kilo ve kas kütlesini hızla büyütür; fazla kütle hareket kabiliyetini yavaşlatır.',
    fatDeltaPerSession: 0.55,
    muscleDeltaMod: 0.85,
    restRecoveryBonus: 6,
  },
];

export interface TrainingSessionConfig {
  id: TrainingSessionId;
  category: 'muscle' | 'skill' | 'rest';
  nameTr: string;
  daysCost: number;
  costFunds: number;
  injuryHealDays: number;
  restDelta: number;
  cnsFatigueDelta: number;
  muscleDelta: number;
  fatDelta: number;
  masteryXpGain: number;
  statGains: Partial<FighterStats>;
  tradeoffPills: { text: string; positive: boolean }[];
  description: string;
}

export const TRAINING_SESSIONS: TrainingSessionConfig[] = [
  {
    id: 'vo2_cardio',
    category: 'muscle',
    nameTr: 'Kardiyo & Zayıflama Koşusu',
    daysCost: 2,
    costFunds: 75,
    injuryHealDays: 0,
    restDelta: -18,
    cnsFatigueDelta: 11,
    muscleDelta: -0.28,
    fatDelta: -1.25,
    masteryXpGain: 32,
    statGains: { cardio: 3, speed: 2 },
    tradeoffPills: [
      { text: 'Zayıflar (-1.25% Yağ)', positive: true },
      { text: 'Hareket & Hız (+)', positive: true },
      { text: 'Hafif Kas İncelmesi', positive: false },
    ],
    description: 'Karakteri belirgin şekilde zayıflatır, ciğer kapasitesini ve kaçış hızını yükseltir.',
  },
  {
    id: 'hypertrophy_weights',
    category: 'muscle',
    nameTr: 'Ağır Demir & Kas İnşası',
    daysCost: 2,
    costFunds: 110,
    injuryHealDays: 0,
    restDelta: -24,
    cnsFatigueDelta: 19,
    muscleDelta: 1.45,
    fatDelta: -0.1,
    masteryXpGain: 28,
    statGains: { wrestling: 2, chin: 1 },
    tradeoffPills: [
      { text: 'Kas & Güç (+1.45%)', positive: true },
      { text: 'Aşırı Kasta Yavaşlar', positive: false },
      { text: 'O2 Yakımı Artar', positive: false },
    ],
    description: 'Patlayıcı nakavt gücü ekler; ancak %43 kas üstünde hareket kabiliyetini düşürür.',
  },
  {
    id: 'pad_striking',
    category: 'skill',
    nameTr: 'Ayakta Vuruş & Kombo Kampı',
    daysCost: 2,
    costFunds: 130,
    injuryHealDays: 0,
    restDelta: -20,
    cnsFatigueDelta: 14,
    muscleDelta: 0.1,
    fatDelta: -0.35,
    masteryXpGain: 50,
    statGains: { striking: 2, speed: 1 },
    tradeoffPills: [
      { text: 'Vuruş +2 / Hız +1', positive: true },
      { text: '+50 SP Uzmanlığı', positive: true },
    ],
    description: 'Boks, Muay Thai ve Kickboks keskinliğini ve Yetenek Puanı baremini doldurur.',
  },
  {
    id: 'wrestling_cage',
    category: 'skill',
    nameTr: 'Kafes Güreşi & Sprawl Kampı',
    daysCost: 2,
    costFunds: 135,
    injuryHealDays: 0,
    restDelta: -22,
    cnsFatigueDelta: 16,
    muscleDelta: 0.35,
    fatDelta: -0.35,
    masteryXpGain: 50,
    statGains: { wrestling: 2, cardio: 1 },
    tradeoffPills: [
      { text: 'Güreş +2 / Kardiyo +1', positive: true },
      { text: '+50 SP Uzmanlığı', positive: true },
    ],
    description: 'Tel örgü baskısı ve yere alma savunmasını geliştirir.',
  },
  {
    id: 'mat_grappling',
    category: 'skill',
    nameTr: 'BJJ & Sambo Minder Boğuşması',
    daysCost: 2,
    costFunds: 125,
    injuryHealDays: 0,
    restDelta: -19,
    cnsFatigueDelta: 13,
    muscleDelta: 0.15,
    fatDelta: -0.3,
    masteryXpGain: 50,
    statGains: { grappling: 2, chin: 1 },
    tradeoffPills: [
      { text: 'BJJ +2 / Çene +1', positive: true },
      { text: '+50 SP Uzmanlığı', positive: true },
    ],
    description: 'Pes ettirme (Submission) tuzakları ve yer savunmasını güçlendirir.',
  },
  {
    id: 'deep_rest_physio',
    category: 'rest',
    nameTr: 'Derin Uyku & Spor Fizyoterapisi',
    daysCost: 1,
    costFunds: 0,
    injuryHealDays: 1,
    restDelta: 42,
    cnsFatigueDelta: -28,
    muscleDelta: 0,
    fatDelta: 0.05,
    masteryXpGain: 10,
    statGains: {},
    tradeoffPills: [
      { text: 'Enerji +42%', positive: true },
      { text: 'CNS Yorgunluk -28%', positive: true },
    ],
    description: '1 günde hızlı enerji toparlanması ve refleks keskinliği kazandırır.',
  },
  {
    id: 'ice_bath_sleep',
    category: 'rest',
    nameTr: 'Buz Banyosu & Tam Yenilenme',
    daysCost: 2,
    costFunds: 95,
    injuryHealDays: 2,
    restDelta: 80,
    cnsFatigueDelta: -60,
    muscleDelta: 0,
    fatDelta: 0.1,
    masteryXpGain: 15,
    statGains: { chin: 1 },
    tradeoffPills: [
      { text: 'Enerji %100', positive: true },
      { text: 'Sakatlık Riski Sıfırlanır', positive: true },
    ],
    description: 'Büyük unvan maçları öncesi sinir sistemini ve çeneyi tam forma sokar.',
  },
  {
    id: 'medical_clinic',
    category: 'rest',
    nameTr: 'Spor Hekimi & Kriyoterapi Kliniği',
    daysCost: 2,
    costFunds: 450,
    injuryHealDays: 6,
    restDelta: 90,
    cnsFatigueDelta: -70,
    muscleDelta: 0,
    fatDelta: 0,
    masteryXpGain: 0,
    statGains: {},
    tradeoffPills: [
      { text: 'Yara İyileşme -6 Gün', positive: true },
      { text: 'Enerji %95+ / CNS Sıfır', positive: true },
      { text: 'Ücret: $450', positive: false },
    ],
    description: 'Kaş açılması, kaburga ve diz yaralarını hızla iyileştirir; sinir sistemini yeniler.',
  },
];
