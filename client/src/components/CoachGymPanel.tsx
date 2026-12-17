// ============================================================================
// DFC KOÇ KAMPI v3.0 — SADELEŞTİRİLMİŞ 3 SÜTUN + ANIME.JS CANLI DENGE PANELİ
// Karmaşa YOK: [1. VÜCUT (KAS / KARDİYO / DİYET)] | [2. TEKNİK] | [3. DİNLENME]
// ============================================================================
import React, { useEffect, useRef, useState } from 'react';
import anime from 'animejs';
import { Activity, AlertTriangle, BatteryCharging, DollarSign, Dumbbell, Flame, HeartPulse, ShieldAlert, Swords, Wind } from 'lucide-react';
import { DIET_PLANS, TRAINING_SESSIONS } from '../data/trainingPlans';
import {
  computeGrappleExertionMultiplier,
  evaluateBiomechanics,
  getWeightClass,
} from '../engine/anthropometrics';
import {
  changeDietPlan,
  executeTrainingSession,
  getCampEfficiencyMult,
  isRingRustActive,
  SP_MASTERY_XP_REQUIRED,
} from '../engine/coachSystem';
import { sfxEngine } from '../engine/sfxEngine';
import type { CareerState, DietPlanId, FighterProfile, TrainingSessionId } from '../types/game';

interface CoachGymPanelProps {
  fighter: FighterProfile;
  career: CareerState;
  onUpdateState: (fighter: FighterProfile, career: CareerState) => void;
}

type GymPillar = 'body' | 'tech' | 'recovery';

export const CoachGymPanel: React.FC<CoachGymPanelProps> = ({
  fighter,
  career,
  onUpdateState,
}) => {
  const [pillar, setPillar] = useState<GymPillar>('body');
  const [lastFeedback, setLastFeedback] = useState<string>('');
  const metricsRef = useRef<HTMLDivElement | null>(null);

  const bio = evaluateBiomechanics(fighter);
  const weightClass = getWeightClass(fighter.weightKg);
  const campFunds = career.campFunds ?? 1200;
  const campEffPct = Math.round(getCampEfficiencyMult(career.sessionsSinceLastFight ?? 0) * 100);
  const grappleExert = computeGrappleExertionMultiplier(fighter);
  const ringRust = isRingRustActive(career);
  const activeInjuries = fighter.injuries ?? [];

  // anime.js ile metrik kartları yumuşak pulse/giriş animasyonu
  useEffect(() => {
    if (!metricsRef.current) return;
    anime({
      targets: metricsRef.current.querySelectorAll('.dfc-bio-metric'),
      scale: [0.96, 1],
      opacity: [0.85, 1],
      delay: anime.stagger(35),
      duration: 360,
      easing: 'easeOutCubic',
    });
  }, [fighter.weightKg, fighter.musclePct, fighter.bodyFatPct, fighter.restPct, pillar]);

  const handleDietSelect = (dietId: DietPlanId) => {
    sfxEngine.playUiClick();
    const updated = changeDietPlan(fighter, dietId);
    onUpdateState(updated, career);
    const plan = DIET_PLANS.find((d) => d.id === dietId);
    setLastFeedback(`Beslenme planı güncellendi: ${plan?.nameTr}`);
  };

  const handleRunSession = (sessionId: TrainingSessionId) => {
    sfxEngine.playUiConfirm();
    const outcome = executeTrainingSession(fighter, career, sessionId);
    onUpdateState(outcome.fighter, outcome.career);
    setLastFeedback(outcome.summaryTr);
  };

  const bodySessions = TRAINING_SESSIONS.filter((s) => s.category === 'muscle');
  const skillSessions = TRAINING_SESSIONS.filter((s) => s.category === 'skill');
  const restSessions = TRAINING_SESSIONS.filter((s) => s.category === 'rest');

  const powerScore = Math.min(100, Math.round(bio.strikePowerMult * 72));
  const cardioEnduranceScore = Math.min(100, Math.max(15, Math.round((2.05 - bio.o2DrainMult) * 78)));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* ATLETİK DENGE & HAREKET KABİLİYETİ ÖZETİ */}
      <div className="glass-panel" ref={metricsRef}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
          <div>
            <span className="pill-badge pill-cyan">FİZİKSEL DENGE RADARI</span>
            <h3 style={{ fontSize: '1.08rem', fontWeight: 800, marginTop: '6px' }}>
              {bio.bodyArchetypeTr}
            </h3>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
            <div className="pill-badge pill-gold" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <DollarSign size={13} /> BÜTÇE: ${campFunds}
            </div>
            <div className="pill-badge" style={{ borderColor: campEffPct <= 45 ? '#f43f5e' : '#10b981', color: campEffPct <= 45 ? '#fda4af' : '#6ee7b7' }}>
              KAMP VERİMİ: %{campEffPct}
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '0.88rem', fontWeight: 800, color: '#f8fafc' }}>
                {fighter.weightKg} kg • {weightClass.nameTr}
              </div>
              <div style={{ fontSize: '0.73rem', color: '#94a3b8' }}>
                Kas %{fighter.musclePct.toFixed(1)} • Yağ %{fighter.bodyFatPct.toFixed(1)} • Güreş Eforu x{grappleExert}
              </div>
            </div>
          </div>
        </div>

        {/* 4 Ana Dinamik Gösterge (Kardiyo vs Kas Dengesi!) */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '10px' }}>
          {[
            {
              label: 'Hareket Kabiliyeti',
              value: `${bio.mobilityScore}/100`,
              pct: bio.mobilityScore,
              color: bio.mobilityScore < 55 ? '#f43f5e' : '#06b6d4',
              sub: bio.mobilityScore < 55 ? 'Ağır / Yavaşladı!' : 'Seri & Çevik',
            },
            {
              label: 'Patlayıcı Güç',
              value: `x${bio.strikePowerMult}`,
              pct: powerScore,
              color: '#e11d48',
              sub: fighter.musclePct >= 44 ? 'Yıkıcı Darbeler' : 'Dengeli Vuruş',
            },
            {
              label: 'Nefes / O2 Verimi',
              value: `x${bio.o2DrainMult}`,
              pct: cardioEnduranceScore,
              color: bio.o2DrainMult > 1.18 ? '#f59e0b' : '#10b981',
              sub: bio.o2DrainMult > 1.18 ? 'Çabuk Yorulur' : 'Yüksek Kondisyon',
            },
            {
              label: 'Çene & Refleks',
              value: `x${bio.reflexReactionMult}`,
              pct: Math.round(bio.chinDurabilityMult * 80),
              color: bio.chinDurabilityMult < 0.9 ? '#f43f5e' : '#a855f7',
              sub: `Sakatlık Riski %${bio.injuryRiskPct}`,
            },
          ].map((m) => (
            <div key={m.label} className="dfc-bio-metric metric-tile">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                <span style={{ fontSize: '0.72rem', color: '#94a3b8', fontWeight: 700 }}>{m.label}</span>
                <strong style={{ fontSize: '0.92rem', color: m.color }}>{m.value}</strong>
              </div>
              <div className="meter-track" style={{ marginTop: '6px' }}>
                <div className="meter-fill" style={{ width: `${m.pct}%`, background: m.color }} />
              </div>
              <div style={{ fontSize: '0.68rem', color: '#cbd5e1', marginTop: '5px' }}>{m.sub}</div>
            </div>
          ))}
        </div>

        {/* Uyarı / Durum Notu */}
        <div
          style={{
            marginTop: '12px',
            padding: '10px 12px',
            borderRadius: '10px',
            background: 'rgba(15, 23, 42, 0.72)',
            border: '1px solid rgba(148, 163, 184, 0.14)',
            fontSize: '0.78rem',
            color: '#e2e8f0',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <ShieldAlert size={16} color={bio.mobilityScore < 58 ? '#f43f5e' : '#06b6d4'} />
          <span>{bio.conditionSummaryTr[0]}</span>
        </div>

        {/* Aktif Maç Yaraları & Paslanma (Ring Rust) Uyarısı */}
        {(activeInjuries.length > 0 || ringRust || campEffPct < 100) && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '10px' }}>
            {ringRust && (
              <div style={{ padding: '8px 12px', borderRadius: '8px', background: 'rgba(245, 158, 11, 0.14)', border: '1px solid rgba(245, 158, 11, 0.45)', color: '#fde68a', fontSize: '0.76rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertTriangle size={15} /> PASLANMA (RING RUST) AKTİF: Çok uzun süre dinlenildi — 1. Raund isabetin düştü! Teknik kamp veya maç yap.
              </div>
            )}
            {campEffPct < 100 && (
              <div style={{ padding: '7px 12px', borderRadius: '8px', background: 'rgba(225, 29, 72, 0.10)', border: '1px solid rgba(225, 29, 72, 0.35)', color: '#fda4af', fontSize: '0.75rem', fontWeight: 700 }}>
                AZALAN VERİM UYARISI: Maça çıkmadan arka arkaya idman yapıldığı için gelişim verimi %{campEffPct} seviyesine düştü! Maça çıkınca %100 sıfırlanır.
              </div>
            )}
            {activeInjuries.length > 0 && (
              <div style={{ padding: '9px 12px', borderRadius: '8px', background: 'rgba(225, 29, 72, 0.15)', border: '1px solid rgba(225, 29, 72, 0.5)', display: 'flex', flexDirection: 'column', gap: '5px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#fecdd3', fontSize: '0.77rem', fontWeight: 800 }}>
                  <HeartPulse size={15} color="#fb7185" /> AKTİF MAÇ YARALARI (Dinlenme sekmesinden veya $450 Spor Kliniği ile iyileştir!)
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {activeInjuries.map((inj) => (
                    <span key={inj.id} className="pill-badge" style={{ borderColor: '#f43f5e', color: '#ffe4e6', fontSize: '0.7rem' }}>
                      {inj.nameTr} • {inj.daysRemaining} GÜN ({inj.statPenaltySummary})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Sonraki SP Barı */}
        <div style={{ marginTop: '12px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.73rem', fontWeight: 700, color: '#cbd5e1', marginBottom: '4px' }}>
            <span>Yetenek Puanı (SP) Uzmanlık İlerlemesi (Zorlu Gelişim)</span>
            <span style={{ color: '#f59e0b' }}>
              {fighter.skillMasteryXp} / {SP_MASTERY_XP_REQUIRED} XP
            </span>
          </div>
          <div className="meter-track">
            <div
              className="meter-fill"
              style={{
                width: `${Math.min(100, Math.round((fighter.skillMasteryXp / SP_MASTERY_XP_REQUIRED) * 100))}%`,
                background: 'linear-gradient(90deg, #f59e0b, #fbbf24)',
              }}
            />
          </div>
        </div>
      </div>

      {lastFeedback && (
        <div
          className="glass-panel"
          style={{
            padding: '10px 14px',
            borderColor: 'rgba(245, 158, 11, 0.45)',
            color: '#fde68a',
            fontSize: '0.82rem',
            fontWeight: 700,
          }}
        >
          Gün {career.careerDay} • {lastFeedback}
        </div>
      )}

      {/* 3 SADE ALT SEKME — KARMAŞA YOK! */}
      <div className="segmented-tabs">
        <button
          type="button"
          className={`segmented-tab ${pillar === 'body' ? 'active' : ''}`}
          onClick={() => setPillar('body')}
        >
          <Dumbbell size={15} /> 1. Vücut (Kardiyo / Kas / Diyet)
        </button>
        <button
          type="button"
          className={`segmented-tab ${pillar === 'tech' ? 'active' : ''}`}
          onClick={() => setPillar('tech')}
        >
          <Swords size={15} /> 2. Teknik & SP İdmanı
        </button>
        <button
          type="button"
          className={`segmented-tab ${pillar === 'recovery' ? 'active' : ''}`}
          onClick={() => setPillar('recovery')}
        >
          <BatteryCharging size={15} /> 3. Dinlenme (%{fighter.restPct})
        </button>
      </div>

      {/* SÜTUN 1: VÜCUT — KARDİYO VS KAS & DİYET */}
      {pillar === 'body' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {/* Kardiyo vs Kas İki Büyük Net Kart */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
            {bodySessions.map((s) => {
              const isCardio = s.id === 'vo2_cardio';
              return (
                <div
                  key={s.id}
                  className="glass-panel"
                  style={{
                    borderColor: isCardio ? 'rgba(6, 182, 212, 0.35)' : 'rgba(225, 29, 72, 0.35)',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: '12px',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        {isCardio ? <Wind size={20} color="#06b6d4" /> : <Flame size={20} color="#e11d48" />}
                        <strong style={{ fontSize: '0.96rem' }}>{s.nameTr}</strong>
                      </div>
                      <span className="pill-badge">{s.daysCost} GÜN</span>
                    </div>
                    <p style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '8px', lineHeight: 1.45 }}>
                      {s.description}
                    </p>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '10px' }}>
                      {s.tradeoffPills.map((p) => (
                        <span
                          key={p.text}
                          style={{
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            padding: '3px 8px',
                            borderRadius: '999px',
                            background: p.positive ? 'rgba(16, 185, 129, 0.14)' : 'rgba(244, 63, 94, 0.14)',
                            color: p.positive ? '#34d399' : '#fda4af',
                            border: `1px solid ${p.positive ? 'rgba(16,185,129,0.3)' : 'rgba(244,63,94,0.3)'}`,
                          }}
                        >
                          {p.positive ? '▲' : '▼'} {p.text}
                        </span>
                      ))}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={campFunds < s.costFunds}
                    className={`btn-action ${isCardio ? 'btn-cyan' : 'btn-crimson'}`}
                    style={{ width: '100%', opacity: campFunds < s.costFunds ? 0.45 : 1 }}
                    onClick={() => handleRunSession(s.id)}
                  >
                    {campFunds < s.costFunds
                      ? `YETERSİZ BÜTÇE ($${s.costFunds})`
                      : isCardio
                        ? `KARDİYO YAP (-$${s.costFunds})`
                        : `AĞIRLIK BAS (-$${s.costFunds})`}
                  </button>
                </div>
              );
            })}
          </div>

          {/* Sade Beslenme / Diyet Seçici */}
          <div className="glass-panel">
            <div style={{ fontSize: '0.78rem', fontWeight: 800, color: '#94a3b8', marginBottom: '10px', letterSpacing: '0.06em' }}>
              AKTİF BESLENME PLANI (Her idmanda kilo ve yağ oranını etkiler)
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '9px' }}>
              {DIET_PLANS.map((plan) => {
                const active = fighter.activeDiet === plan.id;
                return (
                  <button
                    key={plan.id}
                    type="button"
                    onClick={() => handleDietSelect(plan.id)}
                    className={`diet-tile ${active ? 'active' : ''}`}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong style={{ fontSize: '0.82rem' }}>{plan.nameTr}</strong>
                      <span className="pill-badge pill-gold" style={{ fontSize: '0.6rem' }}>
                        {plan.tag}
                      </span>
                    </div>
                    <span style={{ fontSize: '0.71rem', color: '#94a3b8', marginTop: '5px' }}>
                      {plan.description}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* SÜTUN 2: TEKNİK & SP ANTRENMANI */}
      {pillar === 'tech' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '12px' }}>
          {skillSessions.map((s) => (
            <div key={s.id} className="glass-panel" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '12px' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong style={{ fontSize: '0.92rem' }}>{s.nameTr}</strong>
                  <span className="pill-badge">{s.daysCost} GÜN</span>
                </div>
                <p style={{ fontSize: '0.77rem', color: '#94a3b8', marginTop: '6px' }}>{s.description}</p>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '10px' }}>
                  {s.tradeoffPills.map((p) => (
                    <span key={p.text} className="pill-badge pill-gold">
                      {p.text}
                    </span>
                  ))}
                </div>
              </div>
              <button
                type="button"
                disabled={campFunds < s.costFunds}
                className="btn-action btn-crimson"
                style={{ width: '100%', opacity: campFunds < s.costFunds ? 0.45 : 1 }}
                onClick={() => handleRunSession(s.id)}
              >
                {campFunds < s.costFunds
                  ? `YETERSİZ BÜTÇE ($${s.costFunds})`
                  : `TEKNİK KAMP YAP (-$${s.costFunds} • ${s.restDelta}% Enerji)`}
              </button>
            </div>
          ))}
        </div>
      )}

      {/* SÜTUN 3: DİNLENME & TOPARLANMA */}
      {pillar === 'recovery' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px' }}>
          {restSessions.map((s) => (
            <div
              key={s.id}
              className="glass-panel"
              style={{
                borderColor: 'rgba(16, 185, 129, 0.35)',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                gap: '12px',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Activity size={18} color="#10b981" />
                    <strong style={{ fontSize: '0.94rem' }}>{s.nameTr}</strong>
                  </div>
                  <span className="pill-badge pill-emerald">{s.daysCost} GÜN</span>
                </div>
                <p style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '8px' }}>{s.description}</p>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '10px' }}>
                  {s.tradeoffPills.map((p) => (
                    <span key={p.text} className="pill-badge pill-emerald">
                      {p.text}
                    </span>
                  ))}
                </div>
              </div>
              <button
                type="button"
                disabled={campFunds < s.costFunds}
                className="btn-action btn-emerald"
                style={{ width: '100%', opacity: campFunds < s.costFunds ? 0.45 : 1 }}
                onClick={() => handleRunSession(s.id)}
              >
                {campFunds < s.costFunds
                  ? `YETERSİZ BÜTÇE ($${s.costFunds})`
                  : s.id === 'medical_clinic'
                    ? `SPOR KLİNİĞİNE GİT (-$${s.costFunds} • YARA -6 GÜN)`
                    : s.costFunds > 0
                      ? `TOPARLANMA UYGULA (-$${s.costFunds})`
                      : 'ÜCRETSİZ DİNLENME UYGULA'}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
