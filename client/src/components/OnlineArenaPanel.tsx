// ============================================================================
// DFC ONLINE PVP ARENA & CANLI SUPABASE / GO PANELİ
// ============================================================================
import React, { useEffect, useState } from 'react';
import { getWeightClass } from '../engine/anthropometrics';
import { calculateFighterPower } from '../engine/coachSystem';
import {
  fetchLiveSupabaseRivals,
  signInWithGitHub,
  syncFighterToSupabaseCloud,
  verifyFighterWithGoServer,
  type LiveCloudRival,
  type ServerValidationResponse,
} from '../lib/supabaseClient';
import type { CareerState, FighterProfile, OpponentFighter } from '../types/game';

interface OnlineArenaPanelProps {
  fighter: FighterProfile;
  career: CareerState;
  onStartOnlineFight: (rival: OpponentFighter, rivalElo: number) => void;
}

function buildFallbackRivals(player: FighterProfile, playerElo: number): LiveCloudRival[] {
  const basePower = calculateFighterPower(player);
  const scale = (v: number, mult: number) => Math.min(98, Math.max(28, Math.round(v * mult)));

  return [
    {
      coachHandle: '@AnadoluCorner_TR',
      elo: Math.max(850, playerElo - 45),
      wins: 12,
      losses: 7,
      weightClass: getWeightClass(player.weightKg).nameTr,
      fighter: {
        id: 'online_rival_fallback_1',
        name: 'Bora "Bozkır" Yiğit',
        nickname: 'Online Koç Rakibi',
        orgTier: 2,
        kind: 'ranked',
        requiredReputation: 0,
        rewardSp: 3,
        rewardRep: 0,
        archetype: 'brawler',
        heightCm: player.heightCm,
        weightKg: player.weightKg,
        musclePct: 42,
        bodyFatPct: 12,
        stance: 'orthodox',
        unlockedSkills: ['box_jab_cross', 'box_liver_hook', 'mt_calf_kick', 'wres_sprawl'],
        stats: {
          striking: scale(basePower, 0.96),
          grappling: scale(basePower, 0.85),
          wrestling: scale(basePower, 0.9),
          cardio: scale(basePower, 0.92),
          chin: scale(basePower, 0.95),
          speed: scale(basePower, 0.93),
        },
        cosmetics: {
          skinTone: '#d49e7a',
          hairStyle: 'buzz',
          hairColor: '#18181b',
          tattooStyle: 'chest_script',
          shortsStyle: 'mexican_mma',
          shortsPrimaryColor: '#111111',
          shortsAccentColor: '#ef4444',
          gloveColor: '#ef4444',
          walkoutHoodie: false,
        },
        scoutReport: 'Aynı sıklette boks ve low kick ağırlıklı dengeli online koç dizilimi.',
        coachCounterTip: 'Güreş veya kontra savunmayla puan üstünlüğü kur.',
      },
    },
  ];
}

export const OnlineArenaPanel: React.FC<OnlineArenaPanelProps> = ({
  fighter,
  career,
  onStartOnlineFight,
}) => {
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [serverCheck, setServerCheck] = useState<ServerValidationResponse | null>(null);
  const [cloudConnected, setCloudConnected] = useState<boolean>(false);
  const [cloudRivals, setCloudRivals] = useState<LiveCloudRival[]>([]);
  const [loadingCloud, setLoadingCloud] = useState<boolean>(true);

  const wc = getWeightClass(fighter.weightKg);

  useEffect(() => {
    let mounted = true;
    verifyFighterWithGoServer(fighter).then((res) => {
      if (mounted) setServerCheck(res);
    });
    return () => {
      mounted = false;
    };
  }, [fighter]);

  useEffect(() => {
    let mounted = true;
    setLoadingCloud(true);
    fetchLiveSupabaseRivals().then((res) => {
      if (!mounted) return;
      setCloudConnected(res.connected);
      setCloudRivals(res.rivals);
      setLoadingCloud(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  const displayedRivals =
    cloudRivals.length > 0 ? cloudRivals : buildFallbackRivals(fighter, career.onlineElo);

  const handleGitHubConnect = async () => {
    const res = await signInWithGitHub();
    setStatusMsg(res.message);
  };

  const handleCloudSync = async () => {
    const res = await syncFighterToSupabaseCloud(fighter, career);
    setStatusMsg(res.message);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div className="noir-card">
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
          <div>
            <span className="comic-badge comic-badge-amber">
              ONLINE PVP ARENA // SUPABASE POSTGRES 17
            </span>
            <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '6px' }}>
              Canlı Supabase PostgreSQL 17 Bulut Veritabanı ve Go Anti-Cheat Eşleştirme Katmanı
            </p>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button type="button" className="noir-btn" onClick={handleGitHubConnect}>
              GITHUB OAUTH GİRİŞ
            </button>
            <button type="button" className="noir-btn noir-btn-amber" onClick={handleCloudSync}>
              BULUTA SENKRONİZE ET
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginTop: '12px' }}>
          <div className="telemetry-pill">
            Supabase Bulut:{' '}
            <strong style={{ color: cloudConnected ? '#a3e635' : '#ff9f1c' }}>
              {loadingCloud
                ? 'BAĞLANIYOR...'
                : cloudConnected
                  ? `CANLI BAĞLI (${cloudRivals.length} RAKİP)`
                  : 'ÇEVRİMDIŞI YEDEK MOD'}
            </strong>
          </div>
          <div className="telemetry-pill">
            Online ELO: <strong style={{ color: '#ff9f1c' }}>{career.onlineElo}</strong>
          </div>
          <div className="telemetry-pill">
            Online Derece:{' '}
            <strong style={{ color: '#a3e635' }}>
              {career.onlineWins}G - {career.onlineLosses}M
            </strong>
          </div>
          <div className="telemetry-pill">
            Aktif Sıkletin: <strong>{wc.nameTr}</strong>
          </div>
          <div className="telemetry-pill">
            Go Anti-Cheat:{' '}
            <strong style={{ color: serverCheck?.serverVerified ? '#a3e635' : '#38bdf8' }}>
              {serverCheck?.serverVerified
                ? `DOĞRULANDI (GÜÇ ${serverCheck.powerRating})`
                : 'HAZIR (:8787)'}
            </strong>
          </div>
        </div>

        {statusMsg && (
          <div style={{ marginTop: '10px', padding: '8px 12px', background: '#11131a', border: '1px solid #38bdf8', borderRadius: '8px', fontSize: '0.79rem', color: '#bae6fd' }}>
            {statusMsg}
          </div>
        )}
      </div>

      <div className="noir-card">
        <div style={{ marginBottom: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span className="comic-badge comic-badge-red">
            CANLI SUPABASE EŞLEŞTİRME & ELO LİDERLİK HAVUZU
          </span>
          {cloudConnected && (
            <span className="comic-badge comic-badge-lime">POSTGRESQL 17 CANLI VERİ</span>
          )}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '12px' }}>
          {displayedRivals.map((r) => (
            <div
              key={r.fighter.id}
              style={{
                padding: '14px',
                borderRadius: '12px',
                background: '#08080c',
                border: '2px solid #2e2e38',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                gap: '10px',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.76rem', fontWeight: 900, color: '#38bdf8' }}>
                    {r.coachHandle}
                  </span>
                  <span className="comic-badge comic-badge-amber">ELO {r.elo}</span>
                </div>
                <h4 style={{ fontSize: '1.02rem', fontWeight: 900, marginTop: '6px' }}>
                  {r.fighter.name}
                </h4>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af' }}>
                  {r.weightClass} • {r.wins}G - {r.losses}M • {r.fighter.heightCm} cm / {r.fighter.weightKg} kg
                </div>
                <p style={{ fontSize: '0.76rem', color: '#d1d5db', marginTop: '8px' }}>
                  {r.fighter.scoutReport}
                </p>
              </div>

              <button
                type="button"
                className="noir-btn noir-btn-primary"
                onClick={() => onStartOnlineFight(r.fighter, r.elo)}
              >
                ONLINE PVP MAÇINA ÇIK (+SP & ELO)
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
