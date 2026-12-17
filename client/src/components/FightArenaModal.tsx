// ============================================================================
// DFC v4.0 — CANLI 3D OKTAGON ARENASI, VS ÇARPIŞMA EKRANI & ARCADE FIGHT HUD
// - Maç öncesi animasyonlu VS Clash Ekranı (Blender 3D portreler + Tale of Tape)
// - @never.seen.red + @betonyumruklar segmentli, gecikmeli hasar izli (ghost bar) HUD
// - DfcFightDirector'a canlı exchangeSeq & isGrounded aktararak gerçek ikili güreş!
// ============================================================================
import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Flame, Shield, Swords, Volume2, VolumeX, Zap } from 'lucide-react';
import { computeGrappleExertionMultiplier, evaluateBiomechanics } from '../engine/anthropometrics';
import { calculateFighterPower } from '../engine/coachSystem';
import {
  applyBetweenRoundCornerAction,
  createInitialFightState,
  evaluateExtraEffortForMatch,
  setFightEffortMode,
  stepFightTick,
  type FightMatchState,
} from '../engine/fightSimulator';
import { sfxEngine } from '../engine/sfxEngine';
import type {
  BetweenRoundActionId,
  CornerTacticId,
  EffortIntensityMode,
  FighterProfile,
  MatchDamageSummary,
  OpponentArchetype,
  OrganizationTier,
} from '../types/game';
import { FighterStage3D } from './FighterStage3D';

interface FightArenaModalProps {
  playerProfile: FighterProfile;
  opponentProfile: FighterProfile;
  opponentArchetype?: OpponentArchetype;
  opponentOrgTier?: OrganizationTier;
  ringRustActive?: boolean;
  arenaTheme: 'underground_gym' | 'pro_spotlight_cage' | 'brutalist_monolith';
  isTitleFight: boolean;
  matchSubtitle: string;
  onFinishMatch: (
    result: 'WIN' | 'LOSS',
    method: 'KO/TKO' | 'SUBMISSION' | 'DECISION',
    round: number,
    clockSec: number,
    damageSummary?: MatchDamageSummary
  ) => void;
}

const CORNER_TACTICS: { id: CornerTacticId; label: string; hint: string }[] = [
  { id: 'balanced', label: 'DENGELİ MERKEZ', hint: 'Tüm açık skilleri akıllıca harmanlar.' },
  { id: 'blitz_ko', label: 'NAKAVT BASKISI!', hint: 'Ağır aparkat/döner tekme arar, risk yüksek.' },
  { id: 'chop_legs', label: 'BACAKLARI DOĞRA!', hint: 'Kaval tekmeleriyle rakibi yavaşlatır.' },
  { id: 'cage_wrestle', label: 'KAFES & MİNDERE AL!', hint: 'Double-leg, suplex, G&P ve BJJ kilidi zorlar.' },
  { id: 'counter_guard', label: 'KAPAN & KONTRA!', hint: 'Sıkı gard + keskin kontra yumruklar.' },
];

const RANGE_LABELS_TR: Record<string, string> = {
  standup: 'AYAKTA ÇATIŞMA',
  clinch: 'KAFES KLİNÇ',
  ground: 'MİNDERDE BOĞUŞMA',
};

export const FightArenaModal: React.FC<FightArenaModalProps> = ({
  playerProfile,
  opponentProfile,
  opponentArchetype = 'brawler',
  opponentOrgTier = 1,
  ringRustActive = false,
  arenaTheme,
  isTitleFight,
  matchSubtitle,
  onFinishMatch,
}) => {
  const [showVsIntro, setShowVsIntro] = useState<boolean>(true);
  const [fight, setFight] = useState<FightMatchState>(() =>
    createInitialFightState(playerProfile, opponentProfile, isTitleFight, opponentOrgTier, ringRustActive)
  );
  const [exchangeSeq, setExchangeSeq] = useState<number>(0);
  const [speedMs, setSpeedMs] = useState<number>(920);
  const [impactFlash, setImpactFlash] = useState<boolean>(false);
  const [muted, setMuted] = useState<boolean>(sfxEngine.isMuted());

  // Delayed trailing damage ghost-bar percentages (classic arcade fighting game feel!)
  const pHpPct = Math.max(0, Math.round((fight.player.hp / fight.player.maxHp) * 100));
  const oHpPct = Math.max(0, Math.round((fight.opponent.hp / fight.opponent.maxHp) * 100));
  const [pGhostHp, setPGhostHp] = useState<number>(100);
  const [oGhostHp, setOGhostHp] = useState<number>(100);

  useEffect(() => {
    const t = window.setTimeout(() => setPGhostHp(pHpPct), 320);
    return () => window.clearTimeout(t);
  }, [pHpPct]);

  useEffect(() => {
    const t = window.setTimeout(() => setOGhostHp(oHpPct), 320);
    return () => window.clearTimeout(t);
  }, [oHpPct]);

  // Pre-Fight VS Clash auto-advance after 1.9s (also skippable instantly!)
  useEffect(() => {
    if (!showVsIntro) return;
    sfxEngine.playUiConfirm();
    const t = window.setTimeout(() => {
      sfxEngine.playBell();
      setShowVsIntro(false);
    }, 1900);
    return () => window.clearTimeout(t);
  }, [showVsIntro]);

  useEffect(() => {
    if (showVsIntro || fight.phase !== 'fighting') return;
    const timer = window.setInterval(() => {
      setFight((prev) => {
        const next = stepFightTick(prev, playerProfile, opponentProfile);
        setExchangeSeq((s) => s + 1);
        if (next.logs[0]?.isCritical) {
          setImpactFlash(true);
          window.setTimeout(() => setImpactFlash(false), 260);
        }
        return next;
      });
    }, speedMs);
    return () => window.clearInterval(timer);
  }, [showVsIntro, fight.phase, speedMs, playerProfile, opponentProfile]);

  const handleInstantSimRound = () => {
    sfxEngine.playUiClick();
    setFight((prev) => {
      let cur = prev;
      let guard = 0;
      while (cur.phase === 'fighting' && guard < 40) {
        cur = stepFightTick(cur, playerProfile, opponentProfile);
        guard++;
      }
      setExchangeSeq((s) => s + 1);
      return cur;
    });
  };

  const handleTacticChange = (tacticId: CornerTacticId) => {
    if (fight.phase !== 'fighting' || fight.tacticCooldownTicks > 0) return;
    sfxEngine.playUiConfirm();
    const meta = CORNER_TACTICS.find((t) => t.id === tacticId);
    setFight((prev) => ({
      ...prev,
      activeTactic: tacticId,
      tacticCooldownTicks: 2,
      latestBanner: `KÖŞE TALİMATI: ${meta?.label ?? tacticId}`,
      logs: [
        {
          id: `tac-${Date.now()}`,
          round: prev.round,
          clockSec: prev.clockSec,
          actor: 'coach',
          bannerTag: 'KOÇ SESLENDİ',
          text: `Köşeden bağırdın: "${meta?.label}" — Dövüşçü yapay zekâ stratejisini anında güncelledi!`,
        },
        ...prev.logs,
      ],
    }));
  };

  const handleCornerBreak = (act: BetweenRoundActionId) => {
    sfxEngine.playBell();
    setFight((prev) => applyBetweenRoundCornerAction(prev, act));
    setExchangeSeq((s) => s + 1);
  };

  const mins = Math.floor(fight.clockSec / 60);
  const secs = String(fight.clockSec % 60).padStart(2, '0');
  const pStamPct = Math.max(0, Math.round((fight.player.stamina / fight.player.maxStamina) * 100));
  const oStamPct = Math.max(0, Math.round((fight.opponent.stamina / fight.opponent.maxStamina) * 100));
  const oppPortraitUrl = `./portraits/${opponentArchetype}.png`;
  const pPower = calculateFighterPower(playerProfile);
  const oPower = calculateFighterPower(opponentProfile);
  const grappleExertMult = fight.player.grappleExertionMult ?? computeGrappleExertionMultiplier(playerProfile);
  const effortPreview = evaluateExtraEffortForMatch(
    playerProfile,
    opponentProfile,
    fight.player.stamina / Math.max(1, fight.player.maxStamina),
    fight.rangeState === 'clinch' || fight.rangeState === 'ground',
    'extra_effort'
  );
  const activeEffortEval = evaluateExtraEffortForMatch(
    playerProfile,
    opponentProfile,
    fight.player.stamina / Math.max(1, fight.player.maxStamina),
    fight.rangeState === 'clinch' || fight.rangeState === 'ground',
    fight.effortMode ?? 'normal'
  );
  const handleEffortChange = (mode: EffortIntensityMode) => {
    sfxEngine.playUiConfirm();
    setFight((prev) => setFightEffortMode(prev, mode));
  };

  return (
    <div className="fight-modal-backdrop">
      <div className="fight-modal-frame">
        {/* PRE-FIGHT ANIMATED VS CLASH SCREEN */}
        {showVsIntro ? (
          <div className="dfc-vs-screen">
            <motion.div
              initial={{ x: -80, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              transition={{ duration: 0.35, ease: 'easeOut' }}
              style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}
            >
              <span className="comic-badge comic-badge-red">KIRMIZI KÖŞE • SENİN DÖVÜŞÇÜN</span>
              <div className="dfc-vs-portrait-box" style={{ borderColor: 'var(--crimson)' }}>
                <img src="./portraits/player_hero.png" alt={playerProfile.name} />
              </div>
              <div className="dfc-display-font" style={{ fontSize: '2rem', fontWeight: 900, fontStyle: 'italic' }}>
                {playerProfile.name}
              </div>
              <div style={{ fontSize: '0.82rem', color: '#cbd5e1', fontWeight: 700 }}>
                {playerProfile.heightCm} CM • {playerProfile.weightKg} KG • GÜÇ {pPower}
              </div>
            </motion.div>

            <motion.div
              initial={{ scale: 0.4, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.3, delay: 0.1 }}
              style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px', textAlign: 'center' }}
            >
              <span className="comic-badge comic-badge-amber">{matchSubtitle}</span>
              <div className="dfc-vs-bolt">VS</div>
              <button
                type="button"
                className="noir-btn noir-btn-primary"
                onClick={() => {
                  sfxEngine.playBell();
                  setShowVsIntro(false);
                }}
              >
                <Swords size={18} /> KAFESİ BAŞLAT!
              </button>
            </motion.div>

            <motion.div
              initial={{ x: 80, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              transition={{ duration: 0.35, ease: 'easeOut' }}
              style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}
            >
              <span className="comic-badge pill-cyan">MAVİ KÖŞE • RAKİP</span>
              <div className="dfc-vs-portrait-box" style={{ borderColor: 'var(--cyan)' }}>
                <img src={oppPortraitUrl} alt={opponentProfile.name} />
              </div>
              <div className="dfc-display-font" style={{ fontSize: '2rem', fontWeight: 900, fontStyle: 'italic' }}>
                {opponentProfile.name}
              </div>
              <div style={{ fontSize: '0.82rem', color: '#cbd5e1', fontWeight: 700 }}>
                {opponentProfile.heightCm} CM • {opponentProfile.weightKg} KG • GÜÇ {oPower}
              </div>
            </motion.div>
          </div>
        ) : (
          <>
            {/* @never.seen.red + @betonyumruklar SEGMENTLİ ARCADE DÖVÜŞ HUD */}
            <div className="arcade-hud">
              {/* Sol: Oyuncunun Dövüşçüsü */}
              <div className="arcade-fighter-head">
                <div
                  className="arcade-portrait-mini"
                  style={{ borderColor: pHpPct < 35 ? 'var(--crimson)' : '#ffffff' }}
                >
                  <img src="./portraits/player_hero.png" alt={fight.player.name} />
                </div>
                <div style={{ flex: 1 }}>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'baseline',
                      marginBottom: '4px',
                    }}
                  >
                    <span className="dfc-display-font" style={{ fontSize: '1.05rem', fontWeight: 900, fontStyle: 'italic' }}>
                      {fight.player.name}
                    </span>
                    <span style={{ fontSize: '0.73rem', fontWeight: 800, color: '#cbd5e1' }}>
                      HP %{pHpPct} • BACAK %{fight.player.legHealth}
                    </span>
                  </div>
                  <div className="arcade-bar-track">
                    <div className="arcade-bar-ghost" style={{ left: 0, width: `${pGhostHp}%` }} />
                    <div
                      className={`arcade-bar-fill-hp ${pHpPct < 35 ? 'danger' : ''}`}
                      style={{ width: `${pHpPct}%` }}
                    />
                  </div>
                  <div className="arcade-bar-track-stam">
                    <div className="arcade-bar-fill-stam" style={{ width: `${pStamPct}%` }} />
                  </div>
                  {(fight.player.liveWounds?.length ?? 0) > 0 && (
                    <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', marginTop: '4px' }}>
                      {fight.player.liveWounds!.map((w) => (
                        <span key={w} style={{ fontSize: '0.62rem', fontWeight: 900, background: 'rgba(225,29,72,0.28)', border: '1px solid #f43f5e', color: '#ffe4e6', padding: '1px 5px', borderRadius: '4px' }}>
                          {w}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Orta: @betonyumruklar Skewed Broadcast Saat & Mesafe Durumu */}
              <div style={{ textAlign: 'center', minWidth: '175px' }}>
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '6px' }}>
                  <div className="comic-badge comic-badge-red" style={{ fontSize: '0.94rem', padding: '4px 14px' }}>
                    SÜRE | {mins}:{secs}
                  </div>
                  <button
                    type="button"
                    className="dfc-cam-chip"
                    onClick={() => setMuted(sfxEngine.toggleMute())}
                    title={muted ? 'Sesi Aç' : 'Sesi Kapat'}
                    aria-label={muted ? 'Sesi Aç' : 'Sesi Kapat'}
                  >
                    {muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
                  </button>
                </div>
                <div
                  className="dfc-display-font"
                  style={{ fontSize: '0.88rem', fontWeight: 900, marginTop: '4px', color: 'var(--gold)' }}
                >
                  RAUND {fight.round} / {fight.maxRounds} • {RANGE_LABELS_TR[fight.rangeState] ?? fight.rangeState}
                </div>
                <div style={{ fontSize: '0.67rem', color: '#9ca3af', fontWeight: 700 }}>{matchSubtitle}</div>
              </div>

              {/* Sağ: Rakip Dövüşçü */}
              <div className="arcade-fighter-head" style={{ flexDirection: 'row-reverse' }}>
                <div
                  className="arcade-portrait-mini"
                  style={{ borderColor: oHpPct < 35 ? 'var(--crimson)' : 'var(--cyan)' }}
                >
                  <img src={oppPortraitUrl} alt={fight.opponent.name} />
                </div>
                <div style={{ flex: 1 }}>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'baseline',
                      marginBottom: '4px',
                    }}
                  >
                    <span style={{ fontSize: '0.73rem', fontWeight: 800, color: '#cbd5e1' }}>
                      BACAK %{fight.opponent.legHealth} • HP %{oHpPct}
                    </span>
                    <span className="dfc-display-font" style={{ fontSize: '1.05rem', fontWeight: 900, fontStyle: 'italic', color: 'var(--cyan)' }}>
                      {fight.opponent.name}
                    </span>
                  </div>
                  <div className="arcade-bar-track">
                    <div className="arcade-bar-ghost" style={{ right: 0, width: `${oGhostHp}%` }} />
                    <div
                      className={`arcade-bar-fill-hp ${oHpPct < 35 ? 'danger' : ''}`}
                      style={{ width: `${oHpPct}%`, marginLeft: 'auto' }}
                    />
                  </div>
                  <div className="arcade-bar-track-stam">
                    <div
                      className="arcade-bar-fill-stam"
                      style={{ width: `${oStamPct}%`, marginLeft: 'auto' }}
                    />
                  </div>
                  {(fight.opponent.liveWounds?.length ?? 0) > 0 && (
                    <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', justifyContent: 'flex-end', marginTop: '4px' }}>
                      {fight.opponent.liveWounds!.map((w) => (
                        <span key={w} style={{ fontSize: '0.62rem', fontWeight: 900, background: 'rgba(225,29,72,0.28)', border: '1px solid #f43f5e', color: '#ffe4e6', padding: '1px 5px', borderRadius: '4px' }}>
                          {w}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* 3D CEL-SHADED OCTAGON + LIVE FIGHT DIRECTOR */}
            <div style={{ position: 'relative', padding: '10px 14px 0' }}>
              <FighterStage3D
                mode="arena"
                arenaTheme={arenaTheme}
                leagueTier={arenaTheme === 'brutalist_monolith' ? 3 : opponentOrgTier}
                heightPx={400}
                exchangeSeq={exchangeSeq}
                impactFlash={impactFlash}
                primaryFighter={{
                  heightCm: playerProfile.heightCm,
                  musclePct: playerProfile.musclePct,
                  bodyFatPct: playerProfile.bodyFatPct,
                  stance: playerProfile.stance,
                  cosmetics: playerProfile.cosmetics,
                  pose: fight.player.pose,
                  isGrounded: fight.player.isGrounded,
                  animSpeedMult: evaluateBiomechanics(playerProfile).animSpeedMult,
                  xPos: fight.player.xPos,
                  facing: 1,
                  bruiseLevel: fight.player.bruiseLevel ?? 0,
                  cutLevel: fight.player.cutLevel ?? 0,
                  staminaRatio: fight.player.stamina / Math.max(1, fight.player.maxStamina),
                }}
                opponentFighter={{
                  heightCm: opponentProfile.heightCm,
                  musclePct: opponentProfile.musclePct,
                  bodyFatPct: opponentProfile.bodyFatPct,
                  stance: opponentProfile.stance,
                  cosmetics: opponentProfile.cosmetics,
                  pose: fight.opponent.pose,
                  isGrounded: fight.opponent.isGrounded,
                  animSpeedMult: evaluateBiomechanics(opponentProfile).animSpeedMult,
                  xPos: fight.opponent.xPos,
                  facing: -1,
                  bruiseLevel: fight.opponent.bruiseLevel ?? 0,
                  cutLevel: fight.opponent.cutLevel ?? 0,
                  staminaRatio: fight.opponent.stamina / Math.max(1, fight.opponent.maxStamina),
                }}
              />

              {/* @betonyumruklar Canlı Çizgi Roman Darbe Bandı */}
              <div
                className="dfc-display-font"
                style={{
                  position: 'absolute',
                  bottom: '12px',
                  left: '50%',
                  transform: 'translateX(-50%) skewX(-10deg)',
                  background: fight.phase === 'finished' ? 'var(--crimson)' : '#06070be8',
                  border: '2px solid #ffffff',
                  boxShadow: '4px 4px 0px #000000',
                  padding: '4px 18px',
                  fontWeight: 900,
                  fontStyle: 'italic',
                  fontSize: '0.96rem',
                  letterSpacing: '0.07em',
                  whiteSpace: 'nowrap',
                  zIndex: 8,
                }}
              >
                {fight.latestBanner}
              </div>
            </div>

            {/* KOÇ KOMUTA PANELİ & SPİKER GÜNLÜĞÜ */}
            <div style={{ padding: '12px 16px 16px', display: 'grid', gridTemplateColumns: '1.15fr 1fr', gap: '14px' }}>
              {/* Sol: Koç Köşe Müdahalesi */}
              <div className="noir-card" style={{ padding: '12px' }}>
                {fight.phase === 'fighting' && (
                  <>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap', gap: '6px' }}>
                      <span className="comic-badge comic-badge-amber">KOÇ KÖŞE TAKTİKLERİ (OTONOM AI)</span>
                      <div style={{ display: 'flex', gap: '6px' }}>
                        <button
                          type="button"
                          className={`noir-btn ${speedMs === 920 ? 'noir-btn-amber' : ''}`}
                          style={{ padding: '4px 9px', fontSize: '0.78rem' }}
                          onClick={() => setSpeedMs(920)}
                        >
                          1X
                        </button>
                        <button
                          type="button"
                          className={`noir-btn ${speedMs === 420 ? 'noir-btn-amber' : ''}`}
                          style={{ padding: '4px 9px', fontSize: '0.78rem' }}
                          onClick={() => setSpeedMs(420)}
                        >
                          2X
                        </button>
                        <button
                          type="button"
                          className="noir-btn"
                          style={{ padding: '4px 9px', fontSize: '0.78rem' }}
                          onClick={handleInstantSimRound}
                        >
                          RAUNDU BİTİR
                        </button>
                      </div>
                    </div>

                    {/* EKSTRA EFOR & GÜREŞ YORGUNLUK ÇARPANI KONTROL BARİ */}
                    <div
                      style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '6px',
                        padding: '6px 8px',
                        marginBottom: '8px',
                        background: '#0b0d14',
                        border: '1px solid #27272a',
                      }}
                    >
                      <div style={{ display: 'flex', gap: '4px', alignItems: 'center', flexWrap: 'wrap' }}>
                        <span style={{ fontSize: '0.68rem', fontWeight: 900, color: '#9ca3af', marginRight: '4px' }}>EFOR:</span>
                        {(
                          [
                            ['conserve', 'EKONOMİK'],
                            ['normal', 'NORMAL'],
                            ['extra_effort', `EKSTRA EFOR! (x${effortPreview.damageMult.toFixed(2)})`],
                          ] as const
                        ).map(([mId, label]) => (
                          <button
                            key={mId}
                            type="button"
                            disabled={mId === 'extra_effort' && pStamPct < 22}
                            className={`noir-btn ${fight.effortMode === mId ? (mId === 'extra_effort' ? 'noir-btn-primary' : 'noir-btn-amber') : ''}`}
                            style={{ padding: '3px 8px', fontSize: '0.70rem' }}
                            onClick={() => handleEffortChange(mId)}
                          >
                            {label}
                          </button>
                        ))}
                      </div>
                      <span style={{ fontSize: '0.67rem', fontWeight: 800, color: grappleExertMult > 1.35 || activeEffortEval.staminaBurnMult > 1.2 ? '#fb7185' : activeEffortEval.staminaBurnMult < 0.85 ? '#a3e635' : '#38bdf8' }}>
                        GÜREŞ x{grappleExertMult.toFixed(2)} • NEFES x{activeEffortEval.staminaBurnMult.toFixed(2)}
                      </span>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '8px' }}>
                      {CORNER_TACTICS.map((t) => (
                        <button
                          key={t.id}
                          type="button"
                          disabled={fight.tacticCooldownTicks > 0 && fight.activeTactic !== t.id}
                          className={`noir-btn ${fight.activeTactic === t.id ? 'noir-btn-primary' : ''}`}
                          style={{
                            flexDirection: 'column',
                            alignItems: 'flex-start',
                            padding: '8px 10px',
                            textAlign: 'left',
                          }}
                          onClick={() => handleTacticChange(t.id)}
                        >
                          <span style={{ fontSize: '0.86rem', fontWeight: 900 }}>{t.label}</span>
                          <span style={{ fontSize: '0.67rem', fontWeight: 600, fontStyle: 'normal', opacity: 0.85, textTransform: 'none', fontFamily: 'Inter, sans-serif' }}>
                            {t.hint}
                          </span>
                        </button>
                      ))}
                    </div>
                  </>
                )}

                {fight.phase === 'round_break' && (
                  <div>
                    <span className="comic-badge comic-badge-lime">60 SANİYE KÖŞE MOLASI — KOÇ MÜDAHALESİ SEÇ!</span>
                    <p style={{ fontSize: '0.8rem', color: '#d1d5db', margin: '8px 0' }}>
                      Dövüşçün tabureye oturdu. {fight.round + 1}. Raund başlamadan önce köşe müdahaleni uygula:
                    </p>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '8px' }}>
                      <button
                        type="button"
                        className="noir-btn noir-btn-primary"
                        onClick={() => handleCornerBreak('ice_adrenaline')}
                      >
                        <Flame size={16} /> BUZ &amp; ADRENALİN (+%18 HP &amp; Bacak Onarımı)
                      </button>
                      <button
                        type="button"
                        className="noir-btn noir-btn-amber"
                        onClick={() => handleCornerBreak('deep_oxygen')}
                      >
                        <Zap size={16} /> DERİN OKSİJEN PROTOKOLÜ (+%58 Kondisyon)
                      </button>
                      <button
                        type="button"
                        className="noir-btn"
                        onClick={() => handleCornerBreak('spot_weakness')}
                      >
                        <Shield size={16} /> RAKİP GARD AÇIĞI ANALİZİ (+%9 Kalıcı İsabet)
                      </button>
                    </div>
                  </div>
                )}

                {fight.phase === 'finished' && fight.winner && fight.finishMethod && (
                  <div style={{ textAlign: 'center', padding: '10px 4px' }}>
                    <span
                      className={`comic-badge ${
                        fight.winner === 'player' ? 'comic-badge-lime' : 'comic-badge-red'
                      }`}
                      style={{ fontSize: '1.05rem', padding: '6px 16px' }}
                    >
                      {fight.winner === 'player' ? 'ZAFER! KÖŞEN KAZANDI!' : 'MAĞLUBİYET!'} — {fight.finishMethod}
                    </span>
                    <p style={{ fontSize: '0.84rem', color: '#e5e7eb', marginTop: '10px' }}>
                      {fight.logs[0]?.text}
                    </p>
                    <button
                      type="button"
                      className="noir-btn noir-btn-primary"
                      style={{ marginTop: '14px', width: '100%' }}
                      onClick={() => {
                        sfxEngine.playUiConfirm();
                        onFinishMatch(
                          fight.winner === 'player' ? 'WIN' : 'LOSS',
                          fight.finishMethod!,
                          fight.round,
                          fight.clockSec,
                          {
                            headHealth: fight.player.headHealth,
                            bodyHealth: fight.player.bodyHealth,
                            legHealth: fight.player.legHealth,
                            wasKnockedDown: fight.winner === 'opponent' && fight.finishMethod === 'KO/TKO',
                            wasSubmitted: fight.winner === 'opponent' && fight.finishMethod === 'SUBMISSION',
                            extraEffortTicksUsed: fight.extraEffortTicksUsed ?? 0,
                          }
                        );
                      }}
                    >
                      SOYUNMA ODASINA DÖN &amp; SONUÇLARI İŞLE
                    </button>
                  </div>
                )}
              </div>

              {/* Sağ: Canlı Maç Spiker Akışı */}
              <div
                className="noir-card"
                style={{
                  padding: '10px 12px',
                  maxHeight: '205px',
                  overflowY: 'auto',
                  background: '#07080d',
                }}
              >
                <div className="dfc-display-font" style={{ fontSize: '0.86rem', fontWeight: 900, color: 'var(--gold)', marginBottom: '6px' }}>
                  CANLI KAFES ANLATIMI
                </div>
                {fight.logs.map((ev) => (
                  <div
                    key={ev.id}
                    style={{
                      fontSize: '0.77rem',
                      padding: '4px 0',
                      borderBottom: '1px solid #1b1e2b',
                      color:
                        ev.actor === 'coach'
                          ? '#ffbe0b'
                          : ev.isCritical
                            ? '#ff4769'
                            : '#d1d5db',
                    }}
                  >
                    <strong>[R{ev.round}]</strong> {ev.text}
                  </div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};
