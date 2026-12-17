// ============================================================================
// DFC: DARK FIGHT CHAMPIONSHIP — ANA UYGULAMA KABUĞU (WEB + MOBİL + MASAÜSTÜ)
// Sinematik Açılış Ekranı + Görsel Nasıl Oynanır Rehberi + 3D Sekizgen Kafes
// ============================================================================
import React, { useEffect, useState } from 'react';
import confetti from 'canvas-confetti';
import {
  Activity,
  AlertTriangle,
  Award,
  BookOpen,
  Crown,
  Dumbbell,
  Flame,
  Globe,
  Home,
  Network,
  RotateCcw,
  Shield,
  Swords,
  UserCheck,
  Volume2,
  VolumeX,
  Wind,
  Zap,
} from 'lucide-react';
import { sfxEngine } from './engine/sfxEngine';
import { ORGANIZATIONS } from './data/organizations';
import { getWeightClass } from './engine/anthropometrics';
import {
  calculateFighterPower,
  createDefaultCareer,
  createDefaultFighter,
  isRingRustActive,
  settleStoryMatch,
} from './engine/coachSystem';
import { opponentToProfile } from './engine/fightSimulator';
import { clearGameLocal, loadGameLocal, saveGameLocal } from './lib/supabaseClient';
import { CoachGymPanel } from './components/CoachGymPanel';
import { FightArenaModal } from './components/FightArenaModal';
import { FighterCreator } from './components/FighterCreator';
import { FighterStage3D } from './components/FighterStage3D';
import { HowToPlayModal } from './components/HowToPlayModal';
import { LeagueCareerPanel } from './components/LeagueCareerPanel';
import { OnlineArenaPanel } from './components/OnlineArenaPanel';
import { SkillWebPanel } from './components/SkillWebPanel';
import { SplashScreen } from './components/SplashScreen';
import type { CareerState, FighterProfile, MatchDamageSummary, OpponentFighter } from './types/game';

type ActiveTab = 'creator' | 'skills' | 'gym' | 'career' | 'online';

interface ActiveMatchContext {
  mode: 'story' | 'online';
  opponent: OpponentFighter;
  isRiskyCallout: boolean;
  rivalElo?: number;
}

export const App: React.FC = () => {
  const [fighter, setFighter] = useState<FighterProfile>(() => {
    const saved = loadGameLocal();
    return saved ? saved.fighter : createDefaultFighter();
  });
  const [career, setCareer] = useState<CareerState>(() => {
    const saved = loadGameLocal();
    return saved ? saved.career : createDefaultCareer();
  });
  const [showSplash, setShowSplash] = useState<boolean>(true);
  const [showGuide, setShowGuide] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<ActiveTab>('career');
  const [activeMatch, setActiveMatch] = useState<ActiveMatchContext | null>(null);
  const [sfxMuted, setSfxMuted] = useState<boolean>(false);

  useEffect(() => {
    saveGameLocal(fighter, career);
  }, [fighter, career]);

  const currentOrg =
    ORGANIZATIONS.find((o) => o.tier === career.currentOrgTier) ?? ORGANIZATIONS[0];
  const weightClass = getWeightClass(fighter.weightKg);
  const powerRating = calculateFighterPower(fighter);

  const handleResetCareer = () => {
    clearGameLocal();
    setFighter(createDefaultFighter());
    setCareer(createDefaultCareer());
    setActiveTab('creator');
    setShowSplash(false);
  };

  const handleFinishMatch = (
    result: 'WIN' | 'LOSS',
    method: 'KO/TKO' | 'SUBMISSION' | 'DECISION',
    round: number,
    clockSec: number,
    damageSummary?: MatchDamageSummary
  ) => {
    if (!activeMatch) return;

    if (activeMatch.mode === 'story') {
      const settled = settleStoryMatch(
        fighter,
        career,
        activeMatch.opponent,
        result,
        method,
        round,
        clockSec,
        activeMatch.isRiskyCallout,
        damageSummary
      );
      setFighter(settled.fighter);
      setCareer(settled.career);

      // Kemer kazanımı veya üst lige terfi kutlaması!
      if (
        result === 'WIN' &&
        (settled.career.lastAlertBanner?.type === 'belt_won' ||
          settled.career.lastAlertBanner?.type === 'promotion')
      ) {
        try {
          confetti({ particleCount: 95, spread: 75, origin: { y: 0.6 } });
        } catch {
          // headless ortamda sessiz geç
        }
      }
    } else {
      const oppElo = activeMatch.rivalElo ?? career.onlineElo;
      const expected = 1 / (1 + Math.pow(10, (oppElo - career.onlineElo) / 400));
      const actual = result === 'WIN' ? 1 : 0;
      const nextElo = Math.max(100, Math.round(career.onlineElo + 32 * (actual - expected)));
      const earnedSp = result === 'WIN' ? activeMatch.opponent.rewardSp : 1;
      const onlinePurse = result === 'WIN' ? 450 : 200;
      const mins = Math.floor(clockSec / 60);
      const secs = String(clockSec % 60).padStart(2, '0');

      setFighter({
        ...fighter,
        skillPoints: fighter.skillPoints + earnedSp,
        restPct: Math.max(15, fighter.restPct - 28),
      });
      setCareer({
        ...career,
        onlineElo: nextElo,
        onlineWins: career.onlineWins + (result === 'WIN' ? 1 : 0),
        onlineLosses: career.onlineLosses + (result === 'LOSS' ? 1 : 0),
        campFunds: (career.campFunds ?? 1200) + onlinePurse,
        sessionsSinceLastFight: 0,
        consecutiveRestSessions: 0,
        daysSinceLastFight: 0,
        matchHistory: [
          {
            id: `onl-${Date.now()}`,
            day: career.careerDay,
            mode: 'online_pvp' as const,
            orgTier: career.currentOrgTier,
            opponentName: `${activeMatch.opponent.name} (Online)`,
            result,
            method,
            round,
            timeFormatted: `${mins}:${secs}`,
            earnedSp,
            reputationDelta: nextElo - career.onlineElo,
            relegated: false,
            beltChange: 'NONE' as const,
          },
          ...career.matchHistory,
        ].slice(0, 30),
      });
    }

    setActiveMatch(null);
  };

  if (showSplash) {
    return (
      <>
        <SplashScreen
          fighter={fighter}
          hasExistingCareer={career.wins + career.losses > 0 || career.careerDay > 1}
          onEnterGame={() => setShowSplash(false)}
          onCreateNewFighter={handleResetCareer}
          onOpenGuide={() => setShowGuide(true)}
        />
        {showGuide && <HowToPlayModal onClose={() => setShowGuide(false)} />}
      </>
    );
  }

  return (
    <div className="dfc-shell">
      {/* ÜST TELEMETRİ & MARKA ÇUBUĞU */}
      <header className="dfc-topbar">
        <div className="dfc-brand">
          <div className="dfc-logo-mark">DFC</div>
          <div>
            <div style={{ fontWeight: 900, fontSize: '1rem', letterSpacing: '0.06em' }}>
              DARK FIGHT CHAMPIONSHIP // IRON CORNER
            </div>
            <div style={{ fontSize: '0.74rem', color: '#9ca3af' }}>
              {currentOrg.nameTr} • 3D Oktagon Kafesi
            </div>
          </div>
        </div>

        <div className="dfc-telemetry-strip">
          <div className="telemetry-pill">
            <span>GÜN:</span>
            <strong>{career.careerDay}</strong>
          </div>
          <div className="telemetry-pill">
            <span>KARİYER:</span>
            <strong style={{ color: '#a3e635' }}>
              {career.wins}G - {career.losses}M ({career.koWins} KO / {career.subWins} SUB)
            </strong>
          </div>
          <div className="telemetry-pill" style={{ borderColor: '#f59e0b' }}>
            <span>BÜTÇE:</span>
            <strong style={{ color: '#fde047' }}>${career.campFunds ?? 1200}</strong>
          </div>
          <div className="telemetry-pill" style={{ borderColor: '#ff9f1c' }}>
            <span>SP:</span>
            <strong style={{ color: '#ff9f1c' }}>{fighter.skillPoints}</strong>
          </div>
          {(fighter.injuries?.length ?? 0) > 0 && (
            <div className="telemetry-pill" style={{ borderColor: '#f43f5e' }}>
              <span>YARA:</span>
              <strong style={{ color: '#fda4af' }}>{fighter.injuries!.length}</strong>
            </div>
          )}
          <div className="telemetry-pill">
            <span>ENERJİ:</span>
            <strong style={{ color: fighter.restPct < 45 ? '#ff2a2a' : '#a3e635' }}>
              %{fighter.restPct}
            </strong>
          </div>
          <button
            type="button"
            className="noir-btn"
            style={{ padding: '6px 10px', fontSize: '0.78rem' }}
            onClick={() => setSfxMuted(sfxEngine.toggleMute())}
            title={sfxMuted ? 'Oyun Sesini Aç' : 'Oyun Sesini Kapat'}
          >
            {sfxMuted ? <VolumeX size={14} /> : <Volume2 size={14} />}
          </button>
          <button
            type="button"
            className="noir-btn noir-btn-amber"
            style={{ padding: '6px 11px', fontSize: '0.78rem' }}
            onClick={() => {
              sfxEngine.playUiClick();
              setShowGuide(true);
            }}
          >
            <BookOpen size={14} /> NASIL OYNANIR?
          </button>
          <button
            type="button"
            className="noir-btn"
            style={{ padding: '6px 11px', fontSize: '0.78rem' }}
            onClick={() => {
              sfxEngine.playUiClick();
              setShowSplash(true);
            }}
            title="Açılış Ekranına Dön"
          >
            <Home size={14} /> MENÜ
          </button>
          <button
            type="button"
            className="noir-btn"
            style={{ padding: '6px 11px', fontSize: '0.78rem' }}
            onClick={() => {
              sfxEngine.playUiConfirm();
              handleResetCareer();
            }}
            title="Yeni Dövüşçü & Kariyer Başlat"
          >
            <RotateCcw size={14} /> SIFIRLA
          </button>
        </div>
      </header>

      {/* ANA 5 SEKME NAVİGASYON */}
      <nav className="dfc-nav">
        <button
          type="button"
          className={`dfc-tab ${activeTab === 'career' ? 'active' : ''}`}
          onClick={() => setActiveTab('career')}
        >
          <Award size={16} /> 3 LİG & HİKAYE
        </button>
        <button
          type="button"
          className={`dfc-tab ${activeTab === 'gym' ? 'active' : ''}`}
          onClick={() => setActiveTab('gym')}
        >
          <Dumbbell size={16} /> KOÇ KAMPI & DİYET
        </button>
        <button
          type="button"
          className={`dfc-tab ${activeTab === 'skills' ? 'active' : ''}`}
          onClick={() => setActiveTab('skills')}
        >
          <Network size={16} /> GELİŞİM AĞI ({fighter.unlockedSkills.length})
        </button>
        <button
          type="button"
          className={`dfc-tab ${activeTab === 'creator' ? 'active' : ''}`}
          onClick={() => setActiveTab('creator')}
        >
          <UserCheck size={16} /> BOY & KOZMETİK
        </button>
        <button
          type="button"
          className={`dfc-tab ${activeTab === 'online' ? 'active' : ''}`}
          onClick={() => setActiveTab('online')}
        >
          <Globe size={16} /> ONLINE PVP ({career.onlineElo})
        </button>
      </nav>

      {/* SOL VİTRİN (3D KAFES & ORGANİK DÖVÜŞÇÜ) + SAĞ AKTİF PANEL */}
      <main className="dfc-main-grid">
        <aside style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div className="noir-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <div>
                <div style={{ fontWeight: 900, fontSize: '1.08rem' }}>{fighter.name.toUpperCase()}</div>
                <div style={{ fontSize: '0.76rem', color: '#ff9f1c', fontWeight: 800 }}>
                  &quot;{fighter.nickname}&quot; • GÜÇ {powerRating}
                </div>
              </div>
              {career.holdsBelt && (
                <span className="comic-badge comic-badge-amber">
                  <Crown size={13} /> KEMER
                </span>
              )}
            </div>

            <FighterStage3D
              mode="showcase"
              arenaTheme={currentOrg.arenaTheme}
              leagueTier={career.currentOrgTier}
              heightPx={340}
              primaryFighter={{
                heightCm: fighter.heightCm,
                musclePct: fighter.musclePct,
                bodyFatPct: fighter.bodyFatPct,
                stance: fighter.stance,
                cosmetics: fighter.cosmetics,
                pose: 'idle',
                facing: 1,
              }}
            />

            {/* Boy / Kilo / Kas / Yağ Özeti */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: '8px',
                marginTop: '10px',
                fontSize: '0.77rem',
              }}
            >
              <div className="telemetry-pill">
                Boy / Reach: <strong>{fighter.heightCm} / {fighter.reachCm} cm</strong>
              </div>
              <div className="telemetry-pill">
                Kilo: <strong>{fighter.weightKg} kg</strong>
              </div>
              <div className="telemetry-pill">
                Kas Oranı: <strong style={{ color: '#ff2a2a' }}>%{fighter.musclePct}</strong>
              </div>
              <div className="telemetry-pill">
                Yağ Oranı: <strong style={{ color: '#38bdf8' }}>%{fighter.bodyFatPct}</strong>
              </div>
            </div>
            <div style={{ marginTop: '6px', fontSize: '0.74rem', color: '#a3e635', fontWeight: 800, textAlign: 'center' }}>
              Aktif Sıklet: {weightClass.nameTr} (Limit: {weightClass.limitKg} kg)
            </div>

            {/* 6 Temel Dövüş İstatistiği (Sıfır Emoji — Keskin Vektör İkonlar) */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '7px', marginTop: '12px' }}>
              {(
                [
                  [Swords, 'Ayakta Vuruş', fighter.stats.striking, '#ff1e42'],
                  [Flame, 'BJJ & Pes Ettirme', fighter.stats.grappling, '#a855f7'],
                  [Dumbbell, 'Güreş & Kafes', fighter.stats.wrestling, '#10e088'],
                  [Wind, 'VO2 Kardiyo', fighter.stats.cardio, '#ffbe0b'],
                  [Shield, 'Çene Dayanıklılığı', fighter.stats.chin, '#f8fafc'],
                  [Zap, 'Hız & Refleks', fighter.stats.speed, '#00d4ff'],
                ] as const
              ).map(([StatIcon, label, val, color]) => (
                <div key={label} className="stat-meter">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.74rem', fontWeight: 800 }}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                      <StatIcon size={13} color={color} /> {label}
                    </span>
                    <span>{val}/100</span>
                  </div>
                  <div className="stat-meter-track">
                    <div
                      className="stat-meter-fill"
                      style={{ width: `${val}%`, background: color }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* SON MAÇ GEÇMİŞİ */}
          <div className="noir-card">
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
              <Activity size={15} />
              <span style={{ fontSize: '0.78rem', fontWeight: 900 }}>SON MAÇ KAYITLARI</span>
            </div>
            {career.matchHistory.length === 0 ? (
              <div style={{ fontSize: '0.77rem', color: '#9ca3af' }}>
                Henüz maç yok. İlk yan dövüşle kafese ısın!
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '185px', overflowY: 'auto' }}>
                {career.matchHistory.slice(0, 8).map((m) => (
                  <div
                    key={m.id}
                    style={{
                      padding: '6px 8px',
                      borderRadius: '6px',
                      background: '#07070a',
                      borderLeft: `3px solid ${m.result === 'WIN' ? '#a3e635' : '#ff2a2a'}`,
                      fontSize: '0.74rem',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 800 }}>
                      <span>
                        {m.result === 'WIN' ? 'ZAFER' : 'YENİLGİ'} vs {m.opponentName}
                      </span>
                      <span>
                        {m.method} (R{m.round} {m.timeFormatted})
                      </span>
                    </div>
                    {m.relegated && (
                      <div style={{ color: '#ff1e42', fontWeight: 900, display: 'flex', alignItems: 'center', gap: '4px', marginTop: '2px' }}>
                        <AlertTriangle size={12} /> LİG DÜŞMESİ YAŞANDI!
                      </div>
                    )}
                    {m.beltChange === 'WON_BELT' && (
                      <div style={{ color: '#ffbe0b', fontWeight: 900, display: 'flex', alignItems: 'center', gap: '4px', marginTop: '2px' }}>
                        <Crown size={12} /> ŞAMPİYONLUK KEMERİ KAZANILDI!
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </aside>

        {/* SAĞ AKTİF SEKME PANELİ */}
        <section>
          {activeTab === 'creator' && (
            <FighterCreator
              fighter={fighter}
              isCareerStarted={career.wins + career.losses > 0}
              onUpdateFighter={setFighter}
            />
          )}
          {activeTab === 'skills' && (
            <SkillWebPanel fighter={fighter} onUpdateFighter={setFighter} />
          )}
          {activeTab === 'gym' && (
            <CoachGymPanel
              fighter={fighter}
              career={career}
              onUpdateState={(f, c) => {
                setFighter(f);
                setCareer(c);
              }}
            />
          )}
          {activeTab === 'career' && (
            <LeagueCareerPanel
              fighter={fighter}
              career={career}
              onStartFight={(opponent, isRiskyCallout) =>
                setActiveMatch({ mode: 'story', opponent, isRiskyCallout })
              }
              onDismissAlert={() =>
                setCareer((prev) => ({ ...prev, lastAlertBanner: undefined }))
              }
            />
          )}
          {activeTab === 'online' && (
            <OnlineArenaPanel
              fighter={fighter}
              career={career}
              onStartOnlineFight={(rival, rivalElo) =>
                setActiveMatch({
                  mode: 'online',
                  opponent: rival,
                  isRiskyCallout: false,
                  rivalElo,
                })
              }
            />
          )}
        </section>
      </main>

      {/* GÖRSEL NASIL OYNANIR REHBERİ MODALI */}
      {showGuide && <HowToPlayModal onClose={() => setShowGuide(false)} />}

      {/* CANLI 3D SEKİZGEN KAFES MAÇI MODALI */}
      {activeMatch && (
        <FightArenaModal
          playerProfile={fighter}
          opponentProfile={opponentToProfile(activeMatch.opponent)}
          opponentArchetype={activeMatch.opponent.archetype}
          opponentOrgTier={activeMatch.opponent.orgTier}
          ringRustActive={isRingRustActive(career)}
          arenaTheme={
            activeMatch.mode === 'online'
              ? 'brutalist_monolith'
              : (ORGANIZATIONS.find((o) => o.tier === activeMatch.opponent.orgTier)?.arenaTheme ??
                'pro_spotlight_cage')
          }
          isTitleFight={activeMatch.opponent.kind === 'champion'}
          matchSubtitle={
            activeMatch.mode === 'online'
              ? `ONLINE PVP ELO MAÇI`
              : activeMatch.isRiskyCallout
                ? `ERKEN MEYDAN OKUMA (LİG DÜŞME RİSKİ!)`
                : `${currentOrg.code} RESMİ KAFES MAÇI`
          }
          onFinishMatch={handleFinishMatch}
        />
      )}
    </div>
  );
};

export default App;
