// ============================================================================
// DFC MULTI-DISCIPLINE SKILL WEB PANEL (ÇOKLU DÖVÜŞ SANATI GELİŞİM AĞI)
// 6 Dövüş Sanatı + Çapraz Stil Melez Zirve (Apex) Ağ Görselleştirmesi
// ============================================================================
import React, { useState } from 'react';
import { MARTIAL_ART_META, SKILL_NODES } from '../data/martialArts';
import { checkSkillUnlock, unlockSkillNode } from '../engine/coachSystem';
import type { FighterProfile, MartialArtId, SkillNode } from '../types/game';

interface SkillWebPanelProps {
  fighter: FighterProfile;
  onUpdateFighter: (next: FighterProfile) => void;
}

export const SkillWebPanel: React.FC<SkillWebPanelProps> = ({ fighter, onUpdateFighter }) => {
  const [selectedSkillId, setSelectedSkillId] = useState<string>('box_philly_shell');
  const [filterArt, setFilterArt] = useState<MartialArtId | 'all'>('all');

  const selectedNode: SkillNode =
    SKILL_NODES.find((n) => n.id === selectedSkillId) ?? SKILL_NODES[0];
  const unlockCheck = checkSkillUnlock(fighter, selectedNode.id);

  // Açılmış olan dövüş sanatlarının sayısı
  const activeArts = Array.from(
    new Set(
      fighter.unlockedSkills
        .map((id) => SKILL_NODES.find((s) => s.id === id)?.art)
        .filter(Boolean)
    )
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Üst Özet Çubuğu */}
      <div className="noir-card" style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
        <div>
          <span className="comic-badge comic-badge-amber">ÇOKLU DÖVÜŞ SANATI GELİŞİM AĞI</span>
          <p style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '6px' }}>
            Birden fazla dövüş stilinde aynı anda ilerleyebilirsin. İki stilde ustalaşmak gizli <strong>MELEZ ZİRVE (APEX)</strong> tekniklerini açar!
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <div className="telemetry-pill">
            <span>Aktif Stiller:</span>
            <strong style={{ color: '#38bdf8' }}>{activeArts.length} Sanat</strong>
          </div>
          <div className="telemetry-pill" style={{ borderColor: '#ff9f1c' }}>
            <span>Yetenek Puanı:</span>
            <strong style={{ color: '#ff9f1c', fontSize: '1rem' }}>{fighter.skillPoints} SP</strong>
          </div>
        </div>
      </div>

      {/* Sanat Filtre Sekmeleri */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '7px' }}>
        <button
          type="button"
          className={`noir-btn ${filterArt === 'all' ? 'noir-btn-amber' : ''}`}
          style={{ padding: '6px 12px', fontSize: '0.75rem' }}
          onClick={() => setFilterArt('all')}
        >
          TÜM AĞ ({SKILL_NODES.length})
        </button>
        {(Object.keys(MARTIAL_ART_META) as MartialArtId[]).map((artKey) => {
          const meta = MARTIAL_ART_META[artKey];
          const countUnlocked = SKILL_NODES.filter(
            (n) => n.art === artKey && fighter.unlockedSkills.includes(n.id)
          ).length;
          const countTotal = SKILL_NODES.filter((n) => n.art === artKey).length;
          return (
            <button
              key={artKey}
              type="button"
              className="noir-btn"
              style={{
                padding: '6px 11px',
                fontSize: '0.74rem',
                borderColor: filterArt === artKey ? meta.accent : '#3f3f46',
                background: filterArt === artKey ? '#1a1a22' : '#0b0b0e',
                color: meta.accent,
              }}
              onClick={() => setFilterArt(artKey)}
            >
              {meta.nameTr} ({countUnlocked}/{countTotal})
            </button>
          );
        })}
      </div>

      {/* İnteraktif SVG Gelişim Ağı Haritası */}
      <div
        className="noir-card"
        style={{
          padding: '12px',
          background: 'radial-gradient(circle at 50% 50%, #12131a 0%, #050507 100%)',
          overflowX: 'auto',
        }}
      >
        <svg
          viewBox="0 0 1000 540"
          style={{ width: '100%', minWidth: '680px', height: '430px', display: 'block' }}
        >
          {/* Bağlantı Çizgileri (Edges) */}
          {SKILL_NODES.map((node) =>
            node.prereqs.map((preId) => {
              const pre = SKILL_NODES.find((s) => s.id === preId);
              if (!pre) return null;
              const bothUnlocked =
                fighter.unlockedSkills.includes(node.id) &&
                fighter.unlockedSkills.includes(pre.id);
              const canAttempt =
                fighter.unlockedSkills.includes(pre.id) &&
                !fighter.unlockedSkills.includes(node.id);
              const dimmed =
                filterArt !== 'all' && node.art !== filterArt && pre.art !== filterArt;

              return (
                <line
                  key={`${pre.id}->${node.id}`}
                  x1={pre.gridX * 10}
                  y1={pre.gridY * 5.4}
                  x2={node.gridX * 10}
                  y2={node.gridY * 5.4}
                  stroke={
                    bothUnlocked
                      ? MARTIAL_ART_META[node.art].accent
                      : canAttempt
                        ? '#f5f5f5'
                        : '#27272a'
                  }
                  strokeWidth={bothUnlocked ? 3.2 : canAttempt ? 2 : 1.4}
                  strokeDasharray={bothUnlocked ? undefined : canAttempt ? '6 4' : undefined}
                  opacity={dimmed ? 0.16 : 0.9}
                />
              );
            })
          )}

          {/* Düğümler (Nodes) */}
          {SKILL_NODES.map((node) => {
            const cx = node.gridX * 10;
            const cy = node.gridY * 5.4;
            const meta = MARTIAL_ART_META[node.art];
            const isUnlocked = fighter.unlockedSkills.includes(node.id);
            const check = checkSkillUnlock(fighter, node.id);
            const isSelected = selectedNode.id === node.id;
            const dimmed = filterArt !== 'all' && node.art !== filterArt;

            return (
              <g
                key={node.id}
                transform={`translate(${cx}, ${cy})`}
                onClick={() => setSelectedSkillId(node.id)}
                style={{ cursor: 'pointer', opacity: dimmed ? 0.22 : 1 }}
              >
                {isSelected && (
                  <circle
                    r={28}
                    fill="none"
                    stroke="#ffffff"
                    strokeWidth={2.5}
                    strokeDasharray="4 3"
                  />
                )}
                <circle
                  r={node.art === 'hybrid' ? 22 : 18}
                  fill={isUnlocked ? meta.accent : check.allowed ? '#1f2937' : '#09090c'}
                  stroke={isUnlocked ? '#ffffff' : check.allowed ? meta.accent : '#3f3f46'}
                  strokeWidth={isUnlocked ? 3 : 2}
                />
                <text
                  textAnchor="middle"
                  dy="4"
                  fill={isUnlocked ? '#050505' : '#f5f5f5'}
                  fontSize="10"
                  fontWeight="900"
                >
                  {meta.code}{node.tier}
                </text>
                <text
                  textAnchor="middle"
                  dy="32"
                  fill={isUnlocked ? '#ffffff' : '#9ca3af'}
                  fontSize="10.5"
                  fontWeight="700"
                >
                  {node.name.length > 22 ? `${node.name.slice(0, 21)}…` : node.name}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Seçili Yetenek İnceleme & Açma Kartı */}
      <div className="noir-card noir-card-amber">
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span
              className="comic-badge"
              style={{ background: MARTIAL_ART_META[selectedNode.art].accent, color: '#050505' }}
            >
              {MARTIAL_ART_META[selectedNode.art].nameTr} // KADEME {selectedNode.tier}
            </span>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 900 }}>{selectedNode.name}</h3>
          </div>
          <span className="comic-badge comic-badge-red">MALİYET: {selectedNode.costSp} SP</span>
        </div>

        <p style={{ marginTop: '10px', fontSize: '0.88rem', color: '#e5e7eb' }}>
          {selectedNode.description}
        </p>
        <p style={{ marginTop: '6px', fontSize: '0.83rem', color: '#a3e635', fontWeight: 700 }}>
          Oynanış Etkisi: {selectedNode.gameplayImpact}
        </p>

        {/* Maç İçi Teknik Telemetrisi */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '10px' }}>
          <span className="telemetry-pill">
            Menzil: <strong>{selectedNode.aiEffect.range.toUpperCase()}</strong>
          </span>
          <span className="telemetry-pill">
            Baz Hasar: <strong>{selectedNode.aiEffect.baseDamage}</strong>
          </span>
          <span className="telemetry-pill">
            Oksijen Maliyeti: <strong>{selectedNode.aiEffect.staminaCost}</strong>
          </span>
          {selectedNode.aiEffect.knockdownChance && (
            <span className="telemetry-pill">
              KO Şansı: <strong style={{ color: '#ff2a2a' }}>+%{Math.round(selectedNode.aiEffect.knockdownChance * 100)}</strong>
            </span>
          )}
          {selectedNode.aiEffect.submissionChance && (
            <span className="telemetry-pill">
              Pes Ettirme: <strong style={{ color: '#38bdf8' }}>+%{Math.round(selectedNode.aiEffect.submissionChance * 100)}</strong>
            </span>
          )}
        </div>

        {/* Zorlu Kilit Şartları */}
        {!unlockCheck.alreadyUnlocked && !unlockCheck.allowed && (
          <div
            style={{
              marginTop: '12px',
              padding: '10px 12px',
              background: '#1a0b0d',
              border: '1px solid #ff2a2a',
              borderRadius: '8px',
            }}
          >
            <div style={{ fontSize: '0.76rem', fontWeight: 900, color: '#ff2a2a', marginBottom: '4px' }}>
              GELİŞİM ŞARTLARI HENÜZ KARŞILANMADI:
            </div>
            <ul style={{ paddingLeft: '18px', fontSize: '0.8rem', color: '#fca5a5' }}>
              {unlockCheck.reasons.map((r, idx) => (
                <li key={idx}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        <div style={{ marginTop: '14px', display: 'flex', justifyContent: 'flex-end' }}>
          <button
            type="button"
            className={`noir-btn ${unlockCheck.allowed ? 'noir-btn-primary' : ''}`}
            disabled={!unlockCheck.allowed}
            onClick={() => onUpdateFighter(unlockSkillNode(fighter, selectedNode.id))}
          >
            {unlockCheck.alreadyUnlocked
              ? 'BU TEKNİK DÖVÜŞÇÜ HAFIZASINDA AKTİF'
              : unlockCheck.allowed
                ? `TEKNİĞİ ÖĞRET (-${selectedNode.costSp} SP)`
                : 'KİLİTLİ — ŞARTLARI TAMAMLA'}
          </button>
        </div>
      </div>
    </div>
  );
};
