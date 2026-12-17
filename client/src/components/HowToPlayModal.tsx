// ============================================================================
// DFC v6.0 — GERÇEK EKRAN GÖRÜNTÜLÜ ETKİLEŞİMLİ "NASIL OYNANIR?" KOÇ REHBERİ
// 6 adımlı görsel kartlar, tıklayıp büyütme (Lightbox) ve adım küçük resimleri!
// ============================================================================
import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  Award,
  Camera,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Crown,
  DollarSign,
  Dumbbell,
  Flame,
  HeartPulse,
  Maximize2,
  Minimize2,
  Network,
  Ruler,
  ShieldAlert,
  Snowflake,
  Swords,
  TrendingUp,
  X,
  Zap,
} from 'lucide-react';
import { sfxEngine } from '../engine/sfxEngine';

interface HowToPlayModalProps {
  onClose: () => void;
}

const GUIDE_STEPS = [
  {
    step: 1,
    imageUrl: './guide/step_1.png',
    badge: 'ADIM 1 // KOZMETİK & BOY-KİLO',
    title: '4 İnsan Yüzü, 11 Saç, Dövme & Boy-Kilo Biyomekaniği',
    icon: Ruler,
    accent: '#ff1e42',
    visualCards: [
      { Icon: Ruler, head: 'Boy -> Orantılı Kilo & Reach', desc: 'Boyu sen belirlersin; doğal iskelet kilosu ve kol uzunluğu orantılı gelir.' },
      { Icon: Swords, head: '4 İnsan Yüzü & 11 Saç + Goatee', desc: 'DfovzGjCRTP top-knot, undercut, 4 çene/yüz kalıbı, keçi sakal ve burun bandı seç.' },
      { Icon: Flame, head: '7 Photoshop Dövme & Kıyafet', desc: 'Göğüs/sırt/kol dövmelerini 360° kamera ve "ARKA / DÖVME" açısıyla anında incele.' },
    ],
  },
  {
    step: 2,
    imageUrl: './guide/step_2.png',
    badge: 'ADIM 2 // KAMP EKONOMİSİ & YARALAR',
    title: 'Bütçe ($), Azalan Verim, Paslanma & Spor Kliniği',
    icon: DollarSign,
    accent: '#ffbe0b',
    visualCards: [
      { Icon: DollarSign, head: '$1.200 Kamp Bütçesi', desc: 'Ağır idmanlar bütçe harcar; maç kazandıkça yüksek ödül kasana akar.' },
      { Icon: TrendingUp, head: 'Azalan Verim (%100 -> %20)', desc: 'Maça çıkmadan peş peşe idman yaparsan verim düşer; her maç sonrası %100 sıfırlanır!' },
      { Icon: HeartPulse, head: 'Paslanma & $450 Spor Kliniği', desc: 'Fazla dinlenmek 1. Raundda paslanma yapar. Sert maç yaralarını klinikle -6 gün hızlandır.' },
    ],
  },
  {
    step: 3,
    imageUrl: './guide/step_3.png',
    badge: 'ADIM 3 // GELİŞİM AĞI',
    title: 'Birden Fazla Dövüş Sanatını Birleştir (Skill Web)',
    icon: Network,
    accent: '#00d4ff',
    visualCards: [
      { Icon: Swords, head: '6 Farklı Disiplin', desc: 'Boks, Muay Thai, BJJ, Güreş, Kickboks ve Sambo ağında çoklu stil geliştir.' },
      { Icon: Dumbbell, head: 'Zorlu Stat & Kas Kapıları', desc: 'Güçlü kilitler yüksek stat ister; akrobatik tekmeler aşırı kaslıyken kilitlenir.' },
      { Icon: Zap, head: 'Melez Zirve (Apex)', desc: 'Yan maçlardan ve idmanlardan 140 XP toplayarak yeni SP ve bitirici kombolar aç.' },
    ],
  },
  {
    step: 4,
    imageUrl: './guide/step_4.png',
    badge: 'ADIM 4 // 80 KLİPLİ 3D KAFES & GÜREŞ EFORU',
    title: 'Dinlenmemiş veya Aşırı Kaslı/Yağlı Dövüşçü Güreşte Yorulur!',
    icon: Activity,
    accent: '#10e088',
    visualCards: [
      { Icon: Activity, head: 'Güreş Efor Çarpanı (x2.65)', desc: 'Dinlenmemiş (<%70) veya aşırı kaslı/yağlı dövüşçü klinç ve yerde nefesini çabuk yakar.' },
      { Icon: Cpu, head: '80 Blender Klibi & Yorgun Duruş', desc: 'Slip-Cross, Wall-Wrestle, Kimura, GroundEscape; stamina %25 altında yorgun animasyon başlar.' },
      { Icon: Camera, head: '360° Kafes & 14FPS Modu', desc: 'Üstten çapraz, Kuşbakışı, Yakın, Arka/Dövme açıları ve Spider-Verse 14FPS modu!' },
    ],
  },
  {
    step: 5,
    imageUrl: './guide/step_5.png',
    badge: 'ADIM 5 // KOÇ TAKTİĞİ & EKSTRA EFOR',
    title: 'Rakibe Göre Ölçekli EKSTRA EFOR & Raund Arası Müdahale',
    icon: Zap,
    accent: '#ef4444',
    visualCards: [
      { Icon: Zap, head: 'Güç Farkına Ölçekli Ekstra Efor', desc: 'EKSTRA EFOR güçlü şampiyonları tek başına ezdirmez; güç farkına göre isabet/hasar verir.' },
      { Icon: ShieldAlert, head: 'Yüksek O2 & Kontra Riski', desc: 'Ekstra Efor 1.85x–2.25x stamina yakar ve kontra riskini artırır; <%22 staminada otomatik kapanır.' },
      { Icon: Snowflake, head: '60 Sn Köşe Molası', desc: 'Raund arasında Buz/Adrenalin, Derin Oksijen veya Rakip Gard Analizi uygula.' },
    ],
  },
  {
    step: 6,
    imageUrl: './guide/step_6.png',
    badge: 'ADIM 6 // 3 LİG & ONLINE PVP',
    title: 'Yan Maçlar, Kemer / Lig Düşmesi & Online Arena',
    icon: Award,
    accent: '#a855f7',
    visualCards: [
      { Icon: Crown, head: '3 Organizasyon (SKL -> EFC -> Apex)', desc: 'Basit, orta ve zor organizasyonlarda yan maçlar ve 5 ana sıralama dövüşçüsü bulunur.' },
      { Icon: ShieldAlert, head: 'Hazırlıksız Çıkma -> Lig Düşmesi!', desc: 'Gelişmeden erken meydan okuyup kaybedersen kemerini ve bulunduğun ligi kaybedersin.' },
      { Icon: Award, head: 'Online PvP & Supabase Bulut', desc: 'ELO sıralamalı Online Arenada rekabet et ve kariyerini buluta kaydet.' },
    ],
  },
];

export const HowToPlayModal: React.FC<HowToPlayModalProps> = ({ onClose }) => {
  const [idx, setIdx] = useState(0);
  const [zoomed, setZoomed] = useState(false);
  const current = GUIDE_STEPS[idx];
  const HeaderIcon = current.icon;

  return (
    <div className="fight-modal-backdrop" onClick={onClose}>
      <motion.div
        initial={{ opacity: 0, scale: 0.94 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.18 }}
        className="noir-card"
        style={{
          width: '100%',
          maxWidth: zoomed ? '980px' : '840px',
          maxHeight: '94vh',
          overflowY: 'auto',
          background: '#0a0c13',
          border: `3px solid ${current.accent}`,
          boxShadow: '8px 8px 0px #000000',
          padding: '20px',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span className="comic-badge" style={{ background: current.accent, color: '#06070b', borderColor: '#06070b' }}>
              {current.badge}
            </span>
            <span className="dfc-display-font" style={{ fontSize: '0.9rem', color: '#9ca3af', fontWeight: 900 }}>
              {idx + 1} / {GUIDE_STEPS.length}
            </span>
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              type="button"
              className="noir-btn"
              style={{ padding: '6px 10px', fontSize: '0.78rem' }}
              onClick={() => {
                sfxEngine.playUiClick();
                setZoomed((z) => !z);
              }}
              aria-label="Görseli Büyüt"
            >
              {zoomed ? <Minimize2 size={14} /> : <Maximize2 size={14} />} {zoomed ? 'KÜÇÜLT' : 'BÜYÜT'}
            </button>
            <button
              type="button"
              className="noir-btn"
              style={{ padding: '6px 12px', fontSize: '0.82rem' }}
              onClick={() => {
                sfxEngine.playUiClick();
                onClose();
              }}
              aria-label="Rehberi Kapat"
            >
              <X size={15} /> KAPAT
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '12px' }}>
          <div
            style={{
              width: 44,
              height: 44,
              background: '#131622',
              border: `2px solid ${current.accent}`,
              transform: 'skewX(-8deg)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
            }}
          >
            <HeaderIcon size={22} color={current.accent} />
          </div>
          <h2 className="dfc-display-font" style={{ fontSize: '1.38rem', fontWeight: 900, fontStyle: 'italic', lineHeight: 1.12 }}>
            {current.title}
          </h2>
        </div>

        {/* Gerçek Görsel Ekran Görüntüsü Kartı (Tıkla Büyüt!) */}
        <div
          onClick={() => setZoomed((z) => !z)}
          style={{
            position: 'relative',
            border: `2px solid ${current.accent}`,
            background: '#05060b',
            marginBottom: '12px',
            cursor: 'zoom-in',
            overflow: 'hidden',
          }}
          title="Yakınlaştırmak / normal boyuta dönmek için tıkla"
        >
          <img
            src={current.imageUrl}
            alt={current.title}
            style={{
              width: '100%',
              maxHeight: zoomed ? '460px' : '270px',
              objectFit: 'contain',
              display: 'block',
              margin: '0 auto',
            }}
          />
        </div>

        {/* 6 Adımlı Küçük Resim Geçiş Şeridi */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '6px', marginBottom: '12px' }}>
          {GUIDE_STEPS.map((s, i) => (
            <button
              key={s.step}
              type="button"
              aria-label={`Görsel Adım ${s.step}`}
              onClick={() => {
                sfxEngine.playUiClick();
                setIdx(i);
              }}
              style={{
                padding: 2,
                background: i === idx ? s.accent : '#141824',
                border: `2px solid ${i === idx ? '#ffffff' : '#262b3d'}`,
                cursor: 'pointer',
              }}
            >
              <img
                src={s.imageUrl}
                alt={`Adım ${s.step}`}
                style={{ width: '100%', height: '38px', objectFit: 'cover', display: 'block', opacity: i === idx ? 1 : 0.65 }}
              />
            </button>
          ))}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '10px' }}>
          {current.visualCards.map((card) => {
            const CardIcon = card.Icon;
            return (
              <div
                key={card.head}
                style={{
                  padding: '12px',
                  background: '#0f121b',
                  border: '2px solid #282e40',
                  borderTop: `3px solid ${current.accent}`,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                }}
              >
                <CardIcon size={20} color={current.accent} />
                <div className="dfc-display-font" style={{ fontSize: '0.98rem', fontWeight: 900, color: '#f8fafc' }}>
                  {card.head}
                </div>
                <div style={{ fontSize: '0.78rem', color: '#a1a8bc', lineHeight: 1.4 }}>{card.desc}</div>
              </div>
            );
          })}
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '16px' }}>
          <button
            type="button"
            className="noir-btn"
            disabled={idx === 0}
            onClick={() => {
              sfxEngine.playUiClick();
              setIdx((p) => Math.max(0, p - 1));
            }}
          >
            <ChevronLeft size={16} /> ÖNCEKİ
          </button>

          <div style={{ display: 'flex', gap: '7px' }}>
            {GUIDE_STEPS.map((s, i) => (
              <button
                key={s.step}
                type="button"
                aria-label={`Adım ${s.step}`}
                onClick={() => {
                  sfxEngine.playUiClick();
                  setIdx(i);
                }}
                style={{
                  width: i === idx ? 26 : 10,
                  height: 8,
                  border: 'none',
                  cursor: 'pointer',
                  transform: 'skewX(-12deg)',
                  background: i === idx ? current.accent : '#343b4e',
                  transition: 'all 0.16s ease',
                }}
              />
            ))}
          </div>

          {idx < GUIDE_STEPS.length - 1 ? (
            <button
              type="button"
              className="noir-btn noir-btn-amber"
              onClick={() => {
                sfxEngine.playUiClick();
                setIdx((p) => Math.min(GUIDE_STEPS.length - 1, p + 1));
              }}
            >
              SONRAKİ <ChevronRight size={16} />
            </button>
          ) : (
            <button
              type="button"
              className="noir-btn noir-btn-primary"
              onClick={() => {
                sfxEngine.playBell();
                onClose();
              }}
            >
              ANLADIM, KAFESE GİR!
            </button>
          )}
        </div>
      </motion.div>
    </div>
  );
};
