// ============================================================================
// DFC v4.0 — SİNEMATİK ÇİZGİ ROMAN / ARCADE AÇILIŞ EKRANI (SplashScreen)
// - Blender 5.3 render'lı 3D Oktagon Çatışma Videosu (dfc_intro_clash.mp4)
//   + 1 tıkla Canlı 360° Etkileşimli 3D Kafes Önizleme geçişi!
// - Sıfır AI şablonu: keskin eğik dövüş oyunu tipografisi & Web Audio SFX
// ============================================================================
import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { BookOpen, Film, Globe, Play, Shield, Sparkles, Swords, Video } from 'lucide-react';
import { sfxEngine } from '../engine/sfxEngine';
import type { FighterProfile } from '../types/game';
import { FighterStage3D } from './FighterStage3D';

interface SplashScreenProps {
  fighter: FighterProfile;
  hasExistingCareer: boolean;
  onEnterGame: () => void;
  onCreateNewFighter: () => void;
  onOpenGuide: () => void;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({
  fighter,
  hasExistingCareer,
  onEnterGame,
  onCreateNewFighter,
  onOpenGuide,
}) => {
  const [previewMode, setPreviewMode] = useState<'video' | '3d'>('3d');

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '24px 18px',
        background:
          'linear-gradient(125deg, #06070b 0%, #10121d 52%, #190910 100%)',
      }}
    >
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        style={{
          width: '100%',
          maxWidth: '1260px',
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))',
          gap: '24px',
          alignItems: 'center',
        }}
      >
        {/* SOL: MARKA, ÇİZGİ ROMAN KAMPANYA KÜNYESİ & HIZLI BAŞLANGIÇ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
            <span className="comic-badge comic-badge-red" style={{ fontSize: '0.84rem', padding: '4px 14px' }}>
              MMA KOÇLUK &amp; KAFES SİMÜLASYONU
            </span>
            <span className="comic-badge comic-badge-amber">BLENDER 5.3 + UNITY 6 + GO</span>
          </div>

          <div>
            <h1
              className="dfc-display-font"
              style={{
                fontSize: 'clamp(2.8rem, 5.8vw, 4.4rem)',
                fontWeight: 900,
                fontStyle: 'italic',
                lineHeight: 0.94,
                letterSpacing: '0.03em',
                textShadow: '5px 5px 0px #000000',
              }}
            >
              DFC <span style={{ color: 'var(--crimson)' }}>//</span> IRON CORNER
            </h1>
            <p
              style={{
                fontSize: '0.98rem',
                color: '#cbd5e1',
                marginTop: '12px',
                lineHeight: 1.55,
                borderLeft: '4px solid var(--crimson)',
                paddingLeft: '12px',
              }}
            >
              Kafeste yumruk tuşu yok. <strong>Sen Dövüşçü değil, BAŞ KOÇSUN.</strong> Boyunu,
              diyetini, kas-kardiyo dengesini ve 6 farklı dövüş sanatını yönet; dövüşçünü
              3 kafes liginde dünya kemerine taşı.
            </p>
          </div>

          {/* 4 Keskin Özellik Bloğu (Sıfır Emoji!) */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
            <div className="noir-card" style={{ padding: '10px 12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Swords size={20} color="#ff1e42" />
              <div>
                <div className="dfc-display-font" style={{ fontSize: '0.95rem', fontWeight: 900 }}>
                  80 BLENDER KLİP &amp; GÜREŞ
                </div>
                <div style={{ fontSize: '0.72rem', color: '#9ca3af' }}>İkili Klinç, Slam, Armbar, G&amp;P</div>
              </div>
            </div>
            <div className="noir-card" style={{ padding: '10px 12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Shield size={20} color="#ffbe0b" />
              <div>
                <div className="dfc-display-font" style={{ fontSize: '0.95rem', fontWeight: 900 }}>
                  3 KAFES LİGİ &amp; KEMER
                </div>
                <div style={{ fontSize: '0.72rem', color: '#9ca3af' }}>Yan Maç &amp; Lig Düşme Riski</div>
              </div>
            </div>
            <div className="noir-card" style={{ padding: '10px 12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Video size={20} color="#00d4ff" />
              <div>
                <div className="dfc-display-font" style={{ fontSize: '0.95rem', fontWeight: 900 }}>
                  360° CEL-3D OKTAGON
                </div>
                <div style={{ fontSize: '0.72rem', color: '#9ca3af' }}>Mürekkep Kontur &amp; Halftone</div>
              </div>
            </div>
            <div className="noir-card" style={{ padding: '10px 12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Globe size={20} color="#10e088" />
              <div>
                <div className="dfc-display-font" style={{ fontSize: '0.95rem', fontWeight: 900 }}>
                  ONLINE PVP ARENA
                </div>
                <div style={{ fontSize: '0.72rem', color: '#9ca3af' }}>Supabase + Go Anti-Cheat</div>
              </div>
            </div>
          </div>

          {/* Ana Aksiyon Butonları */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '4px' }}>
            <button
              type="button"
              className="noir-btn noir-btn-primary"
              style={{ padding: '15px 22px', fontSize: '1.15rem' }}
              onClick={() => {
                sfxEngine.playBell();
                onEnterGame();
              }}
            >
              <Play size={19} />
              {hasExistingCareer ? 'KARİYERE DEVAM ET (KAFESE GİR)' : 'KAFESE GİR & BAŞLA'}
            </button>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <button
                type="button"
                className="noir-btn noir-btn-amber"
                style={{ padding: '11px 14px' }}
                onClick={() => {
                  sfxEngine.playUiClick();
                  onOpenGuide();
                }}
              >
                <BookOpen size={17} /> NASIL OYNANIR?
              </button>
              <button
                type="button"
                className="noir-btn"
                style={{ padding: '11px 14px' }}
                onClick={() => {
                  sfxEngine.playUiConfirm();
                  onCreateNewFighter();
                }}
              >
                <Sparkles size={17} /> YENİ DÖVÜŞÇÜ
              </button>
            </div>
          </div>
        </div>

        {/* SAĞ: CANLI 3D CEL-OKTAGON & BLENDER SİNEMATİK ÇATIŞMA VİDEOSU */}
        <div className="noir-card noir-card-crimson" style={{ padding: '14px' }}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: '10px',
              gap: '8px',
              flexWrap: 'wrap',
            }}
          >
            <div style={{ display: 'flex', gap: '6px' }}>
              <button
                type="button"
                className={`dfc-cam-chip ${previewMode === '3d' ? 'active' : ''}`}
                onClick={() => {
                  sfxEngine.playUiClick();
                  setPreviewMode('3d');
                }}
              >
                <Video size={13} style={{ display: 'inline', marginRight: 4 }} />
                CANLI 3D KAFES
              </button>
              <button
                type="button"
                className={`dfc-cam-chip ${previewMode === 'video' ? 'active-cyan' : ''}`}
                onClick={() => {
                  sfxEngine.playUiClick();
                  setPreviewMode('video');
                }}
              >
                <Film size={13} style={{ display: 'inline', marginRight: 4 }} />
                3D SİNEMATİK KLİP
              </button>
            </div>
            <span className="dfc-display-font" style={{ fontSize: '0.88rem', fontWeight: 900, color: 'var(--gold)' }}>
              {fighter.name.toUpperCase()} • {fighter.heightCm} CM / {fighter.weightKg} KG
            </span>
          </div>

          {previewMode === 'video' ? (
            <div className="dfc-stage-shell" style={{ height: '430px', background: '#05060a' }}>
              <video
                src="./media/dfc_intro_clash.mp4"
                autoPlay
                loop
                muted
                playsInline
                style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
              />
              <div className="dfc-stage-status-tag">
                <span className="dfc-dot-live" />
                <span>BLENDER EEVEE // DFOVZ TARZ OKTAGON SİNEMATİĞİ</span>
              </div>
            </div>
          ) : (
            <FighterStage3D
              mode="showcase"
              arenaTheme="pro_spotlight_cage"
              heightPx={430}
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
          )}

          <div
            style={{
              marginTop: '10px',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              fontSize: '0.75rem',
              color: '#9ca3af',
              fontWeight: 700,
            }}
          >
            <span>Fareyle sürükleyerek 360° çevir veya sağ alttan Gölge Boksu dene</span>
            <span style={{ color: 'var(--cyan)' }}>v6.0 IRON INK</span>
          </div>
        </div>
      </motion.div>
    </div>
  );
};
