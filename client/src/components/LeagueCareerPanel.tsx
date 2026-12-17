// ============================================================================
// DFC v4.0 — 3 KAFES LİGİ, BLENDER 3D RAKİP PORTRELERİ & KOÇ GÖREV PANOSU
// SIFIR EMOJİ: Her rakip ve şampiyon gerçek Blender 5.3 cel-3D portresiyle gelir!
// ============================================================================
import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Crosshair,
  Crown,
  Dumbbell,
  Flame,
  Lock,
  Shield,
  Swords,
  Trophy,
} from 'lucide-react';
import { getOpponentsByOrg, ORGANIZATIONS } from '../data/organizations';
import { calculateFighterPower, evaluateMatchAccess } from '../engine/coachSystem';
import { sfxEngine } from '../engine/sfxEngine';
import type {
  CareerState,
  FighterProfile,
  OpponentArchetype,
  OpponentFighter,
  OrganizationTier,
} from '../types/game';

interface LeagueCareerPanelProps {
  fighter: FighterProfile;
  career: CareerState;
  onStartFight: (opponent: OpponentFighter, isRiskyCallout: boolean) => void;
  onDismissAlert: () => void;
}

const ARCHETYPE_META: Record<
  OpponentArchetype,
  { label: string; color: string; portrait: string }
> = {
  brawler: { label: 'AĞIR YUMRUK', color: '#ff1e42', portrait: './portraits/brawler.png' },
  muay_thai_clincher: { label: 'MUAY THAI', color: '#ffbe0b', portrait: './portraits/muay_thai_clincher.png' },
  dagestan_wrestler: { label: 'KAFES GÜREŞİ', color: '#10e088', portrait: './portraits/dagestan_wrestler.png' },
  bjj_specialist: { label: 'BJJ KİLİDİ', color: '#a855f7', portrait: './portraits/bjj_specialist.png' },
  counter_sniper: { label: 'KONTRACI', color: '#00d4ff', portrait: './portraits/counter_sniper.png' },
  hybrid_champion: { label: 'MELEZ ŞAMPİYON', color: '#ffbe0b', portrait: './portraits/hybrid_champion.png' },
  sambo_specialist: { label: 'COMBAT SAMBO', color: '#c084fc', portrait: './portraits/sambo_specialist.png' },
  kickboxing_prodigy: { label: 'KİCKBOKS FENOMENİ', color: '#f472b6', portrait: './portraits/kickboxing_prodigy.png' },
};

const TIER_META: Record<OrganizationTier, { code: string; color: string; short: string }> = {
  1: { code: 'I', color: '#fb923c', short: '1. LİG • BASİT' },
  2: { code: 'II', color: '#00d4ff', short: '2. LİG • ORTA' },
  3: { code: 'III', color: '#ffbe0b', short: '3. LİG • ZOR' },
};

export const LeagueCareerPanel: React.FC<LeagueCareerPanelProps> = ({
  fighter,
  career,
  onStartFight,
  onDismissAlert,
}) => {
  const [inspectTier, setInspectTier] = useState<OrganizationTier>(career.currentOrgTier);
  const [viewFilter, setViewFilter] = useState<'all' | 'side' | 'ranked'>('all');

  const activeOrg = ORGANIZATIONS.find((o) => o.tier === inspectTier) ?? ORGANIZATIONS[0];
  const orgOpponents = getOpponentsByOrg(inspectTier);

  const sideFights = orgOpponents.filter((o) => o.kind === 'side');
  const rankedFights = orgOpponents
    .filter((o) => o.kind === 'ranked')
    .sort((a, b) => (b.rank ?? 5) - (a.rank ?? 5));
  const champion = orgOpponents.find((o) => o.kind === 'champion');
  const myPower = calculateFighterPower(fighter);

  useEffect(() => {
    setInspectTier(career.currentOrgTier);
  }, [career.currentOrgTier]);

  const targetRank5Rep = rankedFights[0]?.requiredReputation ?? 60;
  const step1Done = career.leagueReputation >= targetRank5Rep;
  const step2Done = fighter.restPct >= 75 && fighter.unlockedSkills.length >= 2;
  const step3Done = career.holdsBelt && career.currentOrgTier === inspectTier;

  const renderVisualOpponentCard = (opp: OpponentFighter) => {
    const access = evaluateMatchAccess(fighter, career, opp);
    const defeated = career.defeatedOpponentIds.includes(opp.id);
    const arch = ARCHETYPE_META[opp.archetype];
    const oppPower = Math.round(
      (opp.stats.striking +
        opp.stats.grappling +
        opp.stats.wrestling +
        opp.stats.cardio +
        opp.stats.chin +
        opp.stats.speed) /
        6 +
        opp.unlockedSkills.length * 1.8
    );

    const grappleAvg = Math.round((opp.stats.grappling + opp.stats.wrestling) / 2);

    return (
      <div
        key={opp.id}
        className={`noir-card ${opp.kind === 'champion' ? 'noir-card-amber' : ''}`}
        style={{
          padding: '13px',
          background:
            opp.kind === 'champion'
              ? 'linear-gradient(135deg, #1f1708 0%, #0d0f17 100%)'
              : 'linear-gradient(180deg, #141723 0%, #0c0e15 100%)',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          gap: '10px',
          opacity: access.isLocked ? 0.72 : 1,
        }}
      >
        {/* Üst Gerçek Blender 3D Portre + Stil Rozeti + Güç */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div
            className="dfc-opp-portrait"
            style={{ borderColor: opp.kind === 'champion' ? 'var(--gold)' : arch.color }}
          >
            <img src={arch.portrait} alt={opp.name} loading="lazy" />
          </div>

          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
              {opp.kind === 'champion' ? (
                <span className="comic-badge comic-badge-amber">
                  <Crown size={12} /> ŞAMPİYON
                </span>
              ) : opp.kind === 'ranked' ? (
                <span className="comic-badge comic-badge-red">#{opp.rank} ANA RAKİP</span>
              ) : (
                <span className="comic-badge comic-badge-lime">YAN MAÇ</span>
              )}
              <span
                className="dfc-display-font"
                style={{ fontSize: '0.78rem', fontWeight: 900, color: arch.color }}
              >
                {arch.label}
              </span>
              {defeated && <CheckCircle2 size={15} color="#10e088" />}
            </div>

            <div
              className="dfc-display-font"
              style={{
                fontWeight: 900,
                fontSize: '1.14rem',
                marginTop: '3px',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {opp.name}
            </div>
            <div style={{ fontSize: '0.72rem', color: '#9ca3af', fontWeight: 600 }}>
              {opp.heightCm} cm • {opp.weightKg} kg • Ödül:{' '}
              <strong style={{ color: 'var(--gold)' }}>+{opp.rewardSp} SP</strong> / +{opp.rewardRep} İtibar
            </div>
          </div>

          {/* Güç Puanı Rozeti */}
          <div
            style={{
              padding: '5px 9px',
              background: '#06070b',
              border: `2px solid ${oppPower > myPower + 6 ? 'var(--crimson)' : 'var(--emerald)'}`,
              boxShadow: '2px 2px 0px #000000',
              textAlign: 'center',
              flexShrink: 0,
            }}
          >
            <div style={{ fontSize: '0.6rem', color: '#9ca3af', fontWeight: 800 }}>GÜÇ</div>
            <div
              className="dfc-display-font"
              style={{
                fontSize: '1.22rem',
                fontWeight: 900,
                color: oppPower > myPower + 6 ? 'var(--crimson)' : 'var(--emerald)',
              }}
            >
              {oppPower}
            </div>
          </div>
        </div>

        {/* 3 Keskin Mini Stat Çubuğu */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px' }}>
          {(
            [
              ['VURUŞ', opp.stats.striking, '#ff1e42'],
              ['YER/GÜREŞ', grappleAvg, '#00d4ff'],
              ['KARDİYO', opp.stats.cardio, '#ffbe0b'],
            ] as const
          ).map(([lbl, val, col]) => (
            <div key={lbl}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.66rem', fontWeight: 800, color: '#a1a8bc' }}>
                <span>{lbl}</span>
                <span>{val}</span>
              </div>
              <div className="stat-meter-track" style={{ height: '6px', marginTop: '2px' }}>
                <div className="stat-meter-fill" style={{ width: `${val}%`, background: col }} />
              </div>
            </div>
          ))}
        </div>

        {/* Kaset Analizi & Koç İpucu (Sıfır Emoji!) */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '7px',
            fontSize: '0.74rem',
            color: '#bae6fd',
            background: '#07090f',
            padding: '6px 9px',
            borderLeft: '3px solid var(--cyan)',
          }}
        >
          <Crosshair size={14} color="#00d4ff" style={{ flexShrink: 0 }} />
          <span>{opp.coachCounterTip}</span>
        </div>

        {/* Kilit / Risk / Aksiyon Butonu */}
        {access.isLocked ? (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.74rem',
              color: '#a1a8bc',
              fontWeight: 800,
              padding: '7px 10px',
              background: '#080a10',
              border: '1px dashed #3f465c',
            }}
          >
            <Lock size={14} color="#ffbe0b" />
            <span>
              KİLİTLİ • Gerekli İtibar: {Math.floor(opp.requiredReputation * 0.40)} (Mevcut: {career.leagueReputation})
            </span>
          </div>
        ) : access.canForceRiskyCallout ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.72rem', color: '#fca5a5', fontWeight: 800 }}>
              <AlertTriangle size={14} color="#ff1e42" />
              <span>Yetersiz İtibar! Yenilirsen Kemer &amp; Lig Düşme Riski!</span>
            </div>
            <button
              type="button"
              className="noir-btn noir-btn-amber"
              style={{ width: '100%' }}
              onClick={() => {
                sfxEngine.playUiConfirm();
                onStartFight(opp, true);
              }}
            >
              <Flame size={15} /> ERKEN MEYDAN OKU (RİSKLİ)
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="noir-btn noir-btn-primary"
            style={{ width: '100%' }}
            onClick={() => {
              sfxEngine.playUiConfirm();
              onStartFight(opp, false);
            }}
          >
            <Swords size={15} /> KAFESE ÇIK &amp; DÖVÜŞ
          </button>
        )}
      </div>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Kemer / Terfi / Lig Düşmesi Bildirim Bandı */}
      {career.lastAlertBanner && (
        <div
          className={`noir-card ${
            career.lastAlertBanner.type === 'relegation' || career.lastAlertBanner.type === 'belt_lost'
              ? 'noir-card-crimson'
              : 'noir-card-amber'
          }`}
          style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}
        >
          <div>
            <span
              className={`comic-badge ${
                career.lastAlertBanner.type === 'relegation' ? 'comic-badge-red' : 'comic-badge-lime'
              }`}
            >
              {career.lastAlertBanner.title}
            </span>
            <p style={{ fontSize: '0.82rem', marginTop: '5px', color: '#f3f4f6' }}>
              {career.lastAlertBanner.detail}
            </p>
          </div>
          <button
            type="button"
            className="noir-btn"
            onClick={() => {
              sfxEngine.playUiClick();
              onDismissAlert();
            }}
          >
            TAMAM
          </button>
        </div>
      )}

      {/* KOÇ GÖREV YOL HARİTASI (Sıfır Emoji — Keskin Vektör İkonlar) */}
      <div className="noir-card" style={{ padding: '12px 14px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
          <span className="comic-badge comic-badge-lime">KOÇ GÖREV PLANI // {activeOrg.code} LİGİ</span>
          <span className="dfc-display-font" style={{ fontSize: '0.92rem', fontWeight: 900, color: 'var(--gold)' }}>
            İTİBAR: {career.leagueReputation} • SIRA:{' '}
            {career.currentRank === 0 ? 'ŞAMPİYON' : career.currentRank <= 5 ? `#${career.currentRank}` : 'SIRA DIŞI'}
          </span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '8px' }}>
          {[
            {
              done: step1Done,
              Icon: Swords,
              title: '1. Yan Maçla İtibar Topla',
              progress: `${Math.min(career.leagueReputation, targetRank5Rep)} / ${targetRank5Rep}`,
            },
            {
              done: step2Done,
              Icon: Dumbbell,
              title: '2. Skill Aç & Dinlen',
              progress: `${fighter.unlockedSkills.length} Skill • %${fighter.restPct} Enerji`,
            },
            {
              done: step3Done,
              Icon: Trophy,
              title: '3. 5 Ana Rakip & Kemer',
              progress: career.holdsBelt ? 'KEMER BELİNDE!' : 'Şampiyonu Devir',
            },
          ].map((q) => {
            const StepIcon = q.done ? CheckCircle2 : q.Icon;
            return (
              <div
                key={q.title}
                style={{
                  padding: '9px 11px',
                  background: q.done ? '#091a12' : '#080a10',
                  border: q.done ? '2px solid var(--emerald)' : '1px solid #2b3042',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px',
                }}
              >
                <StepIcon size={20} color={q.done ? '#10e088' : '#ffbe0b'} />
                <div>
                  <div style={{ fontSize: '0.79rem', fontWeight: 900 }}>{q.title}</div>
                  <div style={{ fontSize: '0.71rem', color: q.done ? '#10e088' : '#9ca3af', fontWeight: 700 }}>
                    {q.progress}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3 KAFES ORGANİZASYONU SEÇİCİSİ */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
        {ORGANIZATIONS.map((org) => {
          const isCurrent = career.currentOrgTier === org.tier;
          const isInspecting = inspectTier === org.tier;
          const meta = TIER_META[org.tier];
          return (
            <button
              key={org.tier}
              type="button"
              onClick={() => {
                sfxEngine.playUiClick();
                setInspectTier(org.tier);
              }}
              style={{
                padding: '11px 12px',
                cursor: 'pointer',
                textAlign: 'left',
                color: '#f8fafc',
                background: isInspecting ? '#171b2a' : '#0a0c13',
                border: isCurrent
                  ? `2px solid ${meta.color}`
                  : isInspecting
                    ? '2px solid #ffffff'
                    : '2px solid #262b3b',
                boxShadow: isInspecting ? '4px 4px 0px #000000' : '2px 2px 0px #000000',
                display: 'flex',
                alignItems: 'center',
                gap: '11px',
              }}
            >
              <div
                className="dfc-display-font"
                style={{
                  width: 38,
                  height: 38,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '1.25rem',
                  fontWeight: 900,
                  fontStyle: 'italic',
                  background: '#06070b',
                  color: meta.color,
                  border: `2px solid ${meta.color}`,
                  transform: 'skewX(-8deg)',
                  flexShrink: 0,
                }}
              >
                {meta.code}
              </div>
              <div style={{ minWidth: 0 }}>
                <div className="dfc-display-font" style={{ fontSize: '0.78rem', fontWeight: 900, color: meta.color }}>
                  {meta.short} {isCurrent ? '• AKTİF' : ''}
                </div>
                <div className="dfc-display-font" style={{ fontSize: '1.05rem', fontWeight: 900, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {org.code} KAFES LİGİ
                </div>
                <div style={{ fontSize: '0.7rem', color: '#9ca3af' }}>Önerilen Güç {org.minRecommendedPower}+</div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Hızlı Filtre Butonları */}
      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <button
          type="button"
          className={`noir-btn ${viewFilter === 'all' ? 'noir-btn-amber' : ''}`}
          style={{ padding: '7px 14px', fontSize: '0.84rem' }}
          onClick={() => {
            sfxEngine.playUiClick();
            setViewFilter('all');
          }}
        >
          <Trophy size={14} /> TÜM KART ({orgOpponents.length})
        </button>
        <button
          type="button"
          className={`noir-btn ${viewFilter === 'side' ? 'noir-btn-amber' : ''}`}
          style={{ padding: '7px 14px', fontSize: '0.84rem' }}
          onClick={() => {
            sfxEngine.playUiClick();
            setViewFilter('side');
          }}
        >
          <Shield size={14} /> YAN DÖVÜŞLER ({sideFights.length})
        </button>
        <button
          type="button"
          className={`noir-btn ${viewFilter === 'ranked' ? 'noir-btn-amber' : ''}`}
          style={{ padding: '7px 14px', fontSize: '0.84rem' }}
          onClick={() => {
            sfxEngine.playUiClick();
            setViewFilter('ranked');
          }}
        >
          <Award size={14} /> 5 ANA RAKİP &amp; ŞAMPİYON (6)
        </button>
      </div>

      {/* YAN DÖVÜŞLER */}
      {(viewFilter === 'all' || viewFilter === 'side') && (
        <div>
          <div style={{ marginBottom: '8px' }}>
            <span className="comic-badge comic-badge-lime">
              <Swords size={13} /> {activeOrg.code} YAN DÖVÜŞLERİ (HIZLI GELİŞİM)
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(305px, 1fr))', gap: '12px' }}>
            {sideFights.map(renderVisualOpponentCard)}
          </div>
        </div>
      )}

      {/* 5 ANA RAKİP & ŞAMPİYON */}
      {(viewFilter === 'all' || viewFilter === 'ranked') && (
        <div>
          <div style={{ marginBottom: '8px' }}>
            <span className="comic-badge comic-badge-red">
              <Crown size={13} /> {activeOrg.code} ANA SIRALAMA &amp; KEMER MAÇI
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(305px, 1fr))', gap: '12px' }}>
            {champion && renderVisualOpponentCard(champion)}
            {rankedFights.map(renderVisualOpponentCard)}
          </div>
        </div>
      )}
    </div>
  );
};
